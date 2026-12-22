from datetime import datetime

import pytest

from astro.memoria import copia
from astro.memoria.cofre import ler_nota, listar_notas
from conftest import falas


def test_le_as_notas_do_laboratorio():
    from pathlib import Path
    pasta = Path(__file__).resolve().parent.parent / "laboratorio"
    assert "estudos.md" in listar_notas(pasta)
    assert "Python" in ler_nota(pasta / "estudos.md")


def test_lembra_depois_de_fechar_e_abrir(criar):
    orq = criar()
    falas(orq, "meu projeto se chama Astro")
    falas(orq, "lembre que eu estudo SQL à noite")
    orq.fechar()
    from astro.modelos.falso import ModeloFalso
    modelo = ModeloFalso()
    falas(criar(modelo), "o que eu te contei?")
    pacote = modelo.pacotes[-1]
    assert any("meu projeto se chama Astro" in m.texto for m in pacote.mensagens)
    assert "eu estudo SQL à noite" in pacote.sistema


def test_busca_ignora_acentos_e_ve_edicao_no_obsidian(criar):
    orq = criar()
    nota = orq.cofre.pasta / "Projetos" / "Viagem.md"
    nota.write_text("Reunião com a agência em março", encoding="utf-8")
    assert orq.busca.procurar("reuniao agencia")[0][0] == "Projetos/Viagem.md"
    nota.write_text("Agora o assunto é bicicleta elétrica", encoding="utf-8")
    assert not orq.busca.procurar("reuniao")
    assert orq.busca.procurar("eletrica")
    nota.unlink()
    assert not orq.busca.procurar("eletrica")


@pytest.mark.parametrize("pergunta", ['"', "a* OR b", "nome:x", "NEAR(", "'; DROP TABLE notas", "-", "???"])
def test_busca_aguenta_simbolos(criar, pergunta):
    criar().busca.procurar(pergunta)


def test_tarefas_usam_as_caixinhas_do_obsidian(criar):
    orq = criar()
    assert falas(orq, "adicionar tarefa enviar relatório") == ["Anotei: enviar relatório."]
    (orq.cofre.pasta / "Tarefas.md").open("a", encoding="utf-8").write("Texto meu\n- [ ] feita no Obsidian\n")
    assert orq.cofre.tarefas() == ["enviar relatório", "feita no Obsidian"]
    falas(orq, "concluir tarefa enviar relatorio".replace("relatorio", "relatório"))
    texto = orq.cofre.ler("Tarefas")
    assert "- [x] enviar relatório" in texto and "Texto meu" in texto
    assert orq.cofre.tarefas() == ["feita no Obsidian"]


def test_nota_existente_nunca_e_apagada_ao_criar(criar):
    cofre = criar().cofre
    cofre.criar("Ideias", "primeira")
    cofre.criar("Ideias", "segunda")
    texto = cofre.ler("Fatos/Ideias.md")
    assert "primeira" in texto and "segunda" in texto


def test_titulo_estranho_vira_nome_seguro(criar):
    cofre = criar().cofre
    nome = cofre.criar("../../fora: do *cofre*?", "x")
    assert nome.startswith("Fatos/") and cofre.existe(nome)


def test_apagar_conversa_limpa_banco_diario_e_busca(criar):
    orq = criar()
    falas(orq, "falei sobre abacaxi")
    velha = orq.conversa
    falas(orq, "nova conversa")
    falas(orq, "falei sobre melancia")
    assert not orq.apagar_conversa(velha)              # sem confirmação, nada acontece
    orq.confirmar = lambda pergunta: True
    assert orq.apagar_conversa(velha)
    diario = orq.cofre.ler(f"Diario/{datetime.now():%Y-%m-%d}")
    assert "abacaxi" not in diario and "melancia" in diario
    assert not orq.banco.procurar("abacaxi") and not orq.busca.procurar("abacaxi")


def test_copia_e_restauracao(criar, tmp_path):
    orq = criar()
    falas(orq, "lembre que gosto de café")
    arquivo = copia.criar(tmp_path)
    falas(orq, "lembre que gosto de chá")
    orq.fechar()
    antes = copia.restaurar(tmp_path, arquivo)
    assert antes.exists()
    novo = criar()
    assert "café" in novo.cofre.fatos() and "chá" not in novo.cofre.fatos()
    assert novo.banco.procurar("café") and not novo.banco.procurar("chá")


def test_restaurar_recusa_zip_malicioso(tmp_path):
    import zipfile
    ruim = tmp_path / "ruim.zip"
    with zipfile.ZipFile(ruim, "w") as z:
        z.writestr("astro.db", "x")
        z.writestr("../fora.txt", "x")
    with pytest.raises(ValueError):
        copia.restaurar(tmp_path, ruim)
