import copy
import json

import pytest

from astro.formatos import ErroDoModelo, Pedido, Resposta
from astro.modelos.falso import ModeloFalso
from astro.nucleo.comandos import entender
from astro.nucleo.configuracao import IAS, Configuracao, erros, padrao
from astro.nucleo.orquestrador import criar_modelo
from conftest import falas

FATOS = ["Meu cachorro se chama Thor.", "Eu nasci em Recife.", "Minha prova é dia 14 de março.",
         "Meu carro é um Gol prata.", "Eu não como camarão."]


@pytest.mark.parametrize("frase, acao, argumentos", [
    ("Que horas são?", "ver_hora", {}),
    ("Bom dia!", "resumo", {}),
    ("Adicionar tarefa enviar relatório à Ana", "adicionar_tarefa", {"texto": "enviar relatório à Ana"}),
    ("me lembra de comprar pão", "adicionar_tarefa", {"texto": "comprar pão"}),
    ("Lembre que meu gato se chama Mimi.", "lembrar", {"fato": "meu gato se chama Mimi"}),
    ("minhas tarefas", "listar_tarefas", {}),
    ("quais são as minhas tarefas?", "listar_tarefas", {}),
    ("como está o clima em São Paulo hoje?", "ver_clima", {"cidade": "São Paulo"}),
    ("clima", "ver_clima", {}),
    ("me mostra as notícias", "ver_noticias", {}),
    ("procure nas notas sobre viagem", "buscar_notas", {"assunto": "viagem"}),
    ("abrir calculadora", "abrir_programa", {"programa": "calculadora"}),
    ("quanto tempo leva para aprender Python?", None, {}),
    ("me explique o que é uma tarefa agendada", None, {}),
    ("abra a nota de estudos", None, {})])
def test_comandos(frase, acao, argumentos):
    assert entender(frase) == (acao, argumentos)


def test_troca_de_modelo_mantem_os_cinco_fatos(criar):
    primeiro, segundo = ModeloFalso(nome="A"), ModeloFalso(["Thor!"], nome="B")
    em_uso = [primeiro]
    orq = criar()
    orq._criar_modelo = lambda cfg: em_uso[0]
    for f in FATOS:
        falas(orq, f)
    em_uso[0] = segundo
    assert falas(orq, "Quais cinco coisas eu contei?") == ["Thor!"]
    recebido = segundo.pacotes[-1].sistema + " ".join(m.texto for m in segundo.pacotes[-1].mensagens)
    assert all(f in recebido for f in FATOS)
    assert [m.modelo for _, m in orq.banco.mensagens(orq.conversa) if m.autor == "astro"] == ["A"] * 5 + ["B"]


class ModeloQueResume(ModeloFalso):
    """Resume copiando as falas da pessoa, para o teste conferir se algum fato se perdeu."""

    def responder(self, pacote):
        if pacote.sistema.startswith("Você resume"):
            texto = pacote.mensagens[0].texto
            return Resposta(" ".join(f for f in FATOS if f in texto))
        return super().responder(pacote)


def test_conversa_longa_e_resumida_e_cabe_no_modelo_menor(criar):
    modelo = ModeloQueResume(limite=4096)
    orq = criar(modelo)
    for f in FATOS:
        falas(orq, f)
    for i in range(40):
        falas(orq, f"Assunto {i}: " + "conversa comprida sobre estudos " * 12)
    falas(orq, "O que você sabe de mim?")
    p = modelo.pacotes[-1]
    tudo = p.sistema + "".join(m.texto for m in p.mensagens)
    assert all(f in tudo for f in FATOS)
    assert len(tudo) // 3 < 4096
    assert len(orq.banco.mensagens(orq.conversa)) == 92        # o original continua inteiro


def test_pergunta_enorme_nao_derruba(criar):
    modelo = ModeloFalso(limite=4096)
    assert falas(criar(modelo), "palavra " * 10_000)
    assert len(modelo.pacotes[-1].mensagens[-1].texto) < 4096 * 3


def test_modelo_pede_ferramenta_e_recebe_o_resultado(criar):
    modelo = ModeloFalso([Resposta(pedidos=[Pedido("adicionar_tarefa", {"texto": "ligar"})]), "Anotado."])
    orq = criar(modelo)
    assert falas(orq, "não quero esquecer de ligar") == ["Anotado."]
    assert orq.cofre.tarefas() == ["ligar"]
    assert modelo.pacotes[-1].passos[0][1] == ["Anotei: ligar."]


@pytest.mark.parametrize("nome, argumentos, decisao", [
    ("executar_comando", {"comando": "dir"}, "negada"),
    ("ferramenta_inventada", {}, "negada"),
    ("buscar_notas", {"assunto": "x", "extra": "y"}, "inválida"),
    ("adicionar_tarefa", {}, "inválida"),
    ("adicionar_tarefa", {"texto": ["lista"]}, "inválida"),
    ("apagar_nota", {"nota": "Perfil.md"}, "recusada por você")])
def test_pedido_ruim_do_modelo_nao_e_feito_e_fica_registrado(criar, nome, argumentos, decisao):
    orq = criar(ModeloFalso([Resposta(pedidos=[Pedido(nome, argumentos)]), "ok"]))
    falas(orq, "faça algo estranho")
    assert orq.banco.acoes()[0][1] == nome and orq.banco.acoes()[0][3] == decisao
    assert orq.cofre.existe("Perfil") and not orq.cofre.tarefas()


def test_nota_fora_do_cofre_e_negada_mesmo_com_confirmacao(criar, tmp_path):
    orq = criar(ModeloFalso([Resposta(pedidos=[Pedido("apagar_nota", {"nota": "../segredo.md"})]), "ok"]))
    (tmp_path / "segredo.md").write_text("x")
    orq.confirmar = lambda pergunta: True
    falas(orq, "faça algo estranho")
    assert (tmp_path / "segredo.md").exists()
    assert orq.banco.acoes()[0][3] == "negada"


def test_apagar_nota_confirmada_vai_para_a_lixeira(criar):
    orq = criar(ModeloFalso([Resposta(pedidos=[Pedido("apagar_nota", {"nota": "Fatos/Velha.md"})]), "ok"]))
    orq.cofre.criar("Velha", "conteúdo")
    orq.confirmar = lambda pergunta: "Fatos/Velha.md" in pergunta
    falas(orq, "tire aquela nota")
    assert not orq.cofre.existe("Fatos/Velha.md")
    assert list((orq.cofre.pasta / ".lixeira").iterdir())


def test_modelo_que_nao_para_de_pedir_acoes(criar):
    orq = criar(ModeloFalso([Resposta(pedidos=[Pedido("ver_hora", {})]) for _ in range(20)]))
    assert "ações demais" in falas(orq, "conte algo")[-1]


def test_modelo_fora_do_ar_nao_suja_o_contexto(criar):
    class Quebrado(ModeloFalso):
        def responder(self, pacote):
            raise ErroDoModelo("Não consegui falar com o Claude.")
    orq = criar()
    bom = ModeloFalso()
    orq._criar_modelo = lambda cfg: Quebrado()
    assert falas(orq, "primeira pergunta") == ["Não consegui falar com o Claude."]
    assert falas(orq, "que horas são")[0].startswith("São")
    orq._criar_modelo = lambda cfg: bom
    falas(orq, "segunda pergunta")
    assert "Não consegui falar" not in " ".join(m.texto for m in bom.pacotes[-1].mensagens)


def test_resumo_do_dia_segue_a_ordem_do_video(criar):
    orq = criar()
    novo = copy.deepcopy(orq.cfg)
    novo["geral"].update(cidade="Campinas", como_me_chamar="Jean")
    orq.aplicar(novo)
    passos = list(orq.atender("bom dia"))
    cartoes = [p.cartao[0] for p in passos if p.cartao]
    assert cartoes == ["relogio", "varredura", "clima", "tarefas", "pensando"] + ["noticia"] * 5 + ["resumo_noticias"]
    assert passos[0].texto.endswith(", Jean.")


def test_sem_internet_responde_com_educacao(criar):
    def fora_do_ar(*a, **k):
        raise OSError("sem rede")
    orq = criar(baixar=fora_do_ar)
    assert "Não consegui" in falas(orq, "clima em Recife")[-1]
    assert "Não consegui" in falas(orq, "notícias")[-1]


def test_interromper_no_meio_guarda_o_que_foi_dito(criar):
    orq = criar()
    g = orq.atender("notícias")
    next(g)
    next(g)
    g.close()
    assert "Manchete de brasil" in orq.banco.mensagens(orq.conversa)[-1][1].texto
    assert falas(orq, "que horas são")          # a vez foi liberada


def test_dado_sensivel_nao_chega_ao_modelo_nem_ao_disco(criar, tmp_path):
    modelo = ModeloFalso()
    orq = criar(modelo)
    falas(orq, "a senha do banco é gato123 e o CPF 529.982.247-25")
    assert "gato123" not in modelo.pacotes[-1].mensagens[-1].texto
    orq.fechar()
    for arquivo in tmp_path.rglob("*"):
        if arquivo.is_file():
            assert b"gato123" not in arquivo.read_bytes() and b"529.982" not in arquivo.read_bytes()


# ---------- configuração ----------
def test_claude_so_com_confirmacao(criar):
    orq = criar()
    novo = copy.deepcopy(orq.cfg)
    novo["geral"]["cidade"] = "Recife"
    assert novo["modelo"]["em_uso"] == "claude-opus-5-6"
    assert not orq.aplicar(novo)                        # sem tela para perguntar, a resposta é não
    assert not orq.cfg["modelo"]["nuvem_autorizada"] and orq.cfg["geral"]["cidade"] == "Recife"
    orq.confirmar = lambda pergunta: True
    assert orq.aplicar(novo) and orq.cfg["modelo"]["nuvem_autorizada"]
    orq.confirmar = lambda pergunta: pytest.fail("trocar entre modelos Claude não pergunta de novo")
    novo = copy.deepcopy(orq.cfg)
    novo["modelo"]["em_uso"] = "claude-haiku-5-5"
    assert orq.aplicar(novo) and orq.cfg["modelo"]["em_uso"] == "claude-haiku-5-5"
    novo["modelo"]["em_uso"] = "sem_ia"
    assert orq.aplicar(novo) and not orq.cfg["modelo"]["nuvem_autorizada"]
    novo["modelo"]["em_uso"] = "claude-opus-5-6"
    orq.confirmar = lambda pergunta: False
    assert not orq.aplicar(novo) and orq.cfg["modelo"]["em_uso"] == "sem_ia"


def test_claude_sem_autorizacao_explica_o_que_fazer():
    with pytest.raises(ErroDoModelo, match="aba IA"):
        criar_modelo(padrao())


def test_cada_ia_da_lista_abre_o_modelo_certo(monkeypatch):
    pytest.importorskip("anthropic")
    from astro.seguranca import chaves
    monkeypatch.setattr(chaves, "ler", lambda nome: "chave-de-teste")
    for codigo in IAS:
        cfg = padrao()
        cfg["modelo"].update(em_uso=codigo, nuvem_autorizada=True)
        assert criar_modelo(cfg).nome in (codigo, f"claude/{codigo}")


def test_ajustes_da_versao_com_ollama_passam_para_o_claude(tmp_path):
    (tmp_path / "config.json").write_text(json.dumps({"geral": {"cidade": "Recife"}, "modelo": {
        "em_uso": "ollama", "ollama_nome": "qwen3.5:4b", "nuvem_autorizada": False}}))
    cfg = Configuracao(tmp_path).dados
    assert cfg["modelo"] == padrao()["modelo"] and cfg["geral"]["cidade"] == "Recife"


def test_configuracao_estragada_volta_ao_padrao(tmp_path):
    (tmp_path / "config.json").write_text("{isso não é json")
    assert Configuracao(tmp_path).dados == padrao()
    (tmp_path / "config.json").write_text(json.dumps({"voz": {"velocidade": 99, "volume": 0.5}, "geral": 3}))
    voz = Configuracao(tmp_path).dados["voz"]
    assert voz["velocidade"] == 1.0 and voz["volume"] == 0.5


def test_valores_errados_nao_sao_salvos(tmp_path):
    cfg = padrao()
    cfg["visual"]["destaque"] = "verde"
    cfg["modelo"]["em_uso"] = "ollama"
    assert {c for c, _ in erros(cfg)} == {"visual.destaque", "modelo.em_uso"}
    with pytest.raises(ValueError):
        Configuracao(tmp_path).salvar(cfg)
