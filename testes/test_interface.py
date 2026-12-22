"""A barra e o painel, sem monitor (o Qt desenha na memória)."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtWidgets import QApplication  # noqa: E402

from astro.interface.app import Trabalho  # noqa: E402
from astro.interface.barra import TAMANHOS, Barra  # noqa: E402
from astro.interface.painel import FUNCOES, Painel  # noqa: E402
from astro.interface.tema import Tema  # noqa: E402
from astro.voz.falar import Fala  # noqa: E402
from astro.voz.ouvir import Ouvido  # noqa: E402

app = QApplication.instance() or QApplication([])


def esperar(condicao, limite=8):
    fim = time.monotonic() + limite
    while not condicao():
        assert time.monotonic() < fim, "demorou demais"
        app.processEvents()
        time.sleep(0.01)


@pytest.mark.parametrize("tema", ["escuro", "claro"])
def test_todos_os_cartoes_desenham(criar, tema):
    orq = criar()
    novo = orq.cfg
    novo["geral"]["cidade"] = "Campinas"
    cartoes = {p.cartao[0]: p.cartao[1] for p in orq.atender("bom dia") if p.cartao}
    cartoes |= {"repouso": {}, "ouvindo": {}, "texto": {"rotulo": "ASTRO", "texto": "oi " * 400},
                "erro": {"texto": "falhou"}}
    assert set(cartoes) == set(TAMANHOS)
    barra = Barra(Tema({**orq.cfg["visual"], "tema": tema, "tamanho": 1.3}))
    for tipo, dados in cartoes.items():
        barra.mostrar(tipo, dados)
        for _ in range(60):
            barra._quadro()
        assert not barra.grab().isNull()
    barra.relogio.stop()


def test_pedido_digitado_passa_pela_barra(criar, tmp_path):
    orq = criar()
    novo = orq.cfg
    novo["voz"]["falar"] = False
    barra = Barra(Tema(orq.cfg["visual"]))
    t = Trabalho(orq, barra, Ouvido(tmp_path), Fala(tmp_path))
    t.start()
    t.pedir("que horas são")
    esperar(lambda: barra.tipo == "relogio")
    t.botao("fechar")
    esperar(lambda: barra.tipo == "repouso")
    t.pedir(None)                              # voz não instalada: explica em vez de travar
    esperar(lambda: barra.tipo == "erro")
    t.encerrar()
    assert not t.is_alive()
    barra.relogio.stop()


def test_painel_salva_e_restaura(criar, tmp_path):
    orq = criar()
    painel = Painel(orq, Fala(tmp_path))
    assert painel.abas.count() == 6
    assert set(FUNCOES) == set(orq.ferramentas)
    avisos = []
    painel.mudou.connect(lambda: avisos.append(1))
    painel.nome.setText("Órion")
    painel.voz.setCurrentIndex(1)
    painel.ias["sem_ia"].setChecked(True)
    painel.salvar()
    assert avisos and orq.cfg["geral"]["nome_do_astro"] == "Órion"
    assert orq.cfg["voz"]["voz"] == "pt_BR-jeff-medium" and orq.cfg["modelo"]["em_uso"] == "sem_ia"
    painel.destaque.setText("roxo")
    painel.salvar()
    assert orq.cfg["visual"]["destaque"] == "" and "cor" in painel.estado.text()
    from astro.nucleo.configuracao import padrao
    painel._preencher(padrao())
    painel.salvar()
    assert orq.cfg == {**padrao(), "modelo": {"em_uso": "sem_ia", "nuvem_autorizada": False}}
    assert "desligado" in painel.estado.text()          # sem autorização, o Claude não liga


def test_orquestrador_troca_a_ia_e_guarda_a_chave(criar, tmp_path, monkeypatch):
    from astro.seguranca import chaves
    cofre = {}
    monkeypatch.setattr(chaves, "ler", lambda nome: cofre.get(nome, ""))
    monkeypatch.setattr(chaves, "salvar", cofre.__setitem__)
    orq = criar()
    orq.confirmar = lambda pergunta: True
    painel = Painel(orq, Fala(tmp_path))
    painel.ias["claude-sonnet-5-6"].setChecked(True)
    painel.chave.setText("chave-de-teste")
    painel.salvar()
    assert orq.cfg["modelo"] == {"em_uso": "claude-sonnet-5-6", "nuvem_autorizada": True}
    assert cofre == {"claude": "chave-de-teste"} and painel.chave.text() == ""
    assert "chave-de-teste" not in orq.config.arquivo.read_text(encoding="utf-8")
