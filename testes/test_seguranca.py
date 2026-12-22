"""Tentativas de burlar a guarda. Todas precisam ser negadas."""
import os

import pytest

from astro.formatos import AcaoNegada
from astro.seguranca import rede
from astro.seguranca.filtro import limpar
from astro.seguranca.guarda import NEGADA, REGRAS, Guarda


@pytest.mark.parametrize("ruim", [
    "../config.json", "..\\config.json", "a/../../astro.db", "/etc/passwd", "C:\\Windows\\win.ini", "C:nota.md",
    "\\\\servidor\\pasta", "nota.md:oculto", "CON", "Fatos/nul.md", "a\0b"])
def test_caminhos_proibidos(tmp_path, ruim):
    (tmp_path / "cofre").mkdir()
    with pytest.raises(AcaoNegada):
        Guarda(tmp_path).caminho(tmp_path / "cofre", ruim)


def test_atalho_para_fora_e_negado(tmp_path):
    dados, fora = tmp_path / "AstroDados", tmp_path / "fora"
    (dados / "cofre").mkdir(parents=True)
    fora.mkdir()
    try:
        os.symlink(fora, dados / "cofre" / "atalho", target_is_directory=True)
    except OSError:
        pytest.skip("o Windows só cria atalhos assim no modo de desenvolvedor")
    with pytest.raises(AcaoNegada):
        Guarda(dados).caminho(dados / "cofre", "atalho/segredo.md")


def test_pasta_vizinha_com_nome_parecido(tmp_path):
    with pytest.raises(AcaoNegada):
        Guarda(tmp_path / "AstroDados").caminho(tmp_path / "AstroDados2", "x.md")


def test_o_que_nao_esta_na_lista_e_negado(tmp_path):
    g = Guarda(tmp_path, lambda: ["ver_hora"])
    assert g.decidir("inventada") == NEGADA
    assert g.decidir("executar_comando") == NEGADA
    assert g.decidir("ver_hora") == NEGADA            # desligada no painel


@pytest.mark.parametrize("url", [
    "http://g1.globo.com/", "https://g1.globo.com.site.ruim/", "https://site.ruim/?g1.globo.com",
    "https://g1.globo.com@site.ruim/", "https://falsoglbimg.com/x", "file:///etc/passwd", "ftp://g1.globo.com/",
    "http://127.0.0.1:8080/", "http://localhost:11434/", "http://192.168.0.1/", "https://g1.globo.com:8443/"])
def test_sites_proibidos(url):
    with pytest.raises(AcaoNegada):
        rede.baixar(url)


def test_ferramenta_nao_envia_dados_para_sites():
    with pytest.raises(AcaoNegada):
        rede.baixar("https://g1.globo.com/", dados=b"segredo")


def test_redirecionamento_para_fora_e_negado():
    import urllib.request
    pedido = urllib.request.Request("https://g1.globo.com/rss/")
    for destino in ("https://site.ruim/", "http://127.0.0.1:11434/api/tags"):
        with pytest.raises(AcaoNegada):
            rede._SemDesvio().redirect_request(pedido, None, 302, "", {}, destino)


def test_filtro_esconde_dados_sensiveis():
    texto = limpar("CPF 529.982.247-25, cartão 4111 1111 1111 1111, minha senha é gato123! e sk-ant-abcdefghijklmnop1234")
    for segredo in ("529.982", "4111", "gato123", "sk-ant"):
        assert segredo not in texto


def test_filtro_nao_estraga_texto_comum():
    for texto in ("Meu telefone é 11 98765-4321", "pedido 12345678901", "a reunião é às 10:30 de 22/12/2026"):
        assert limpar(texto) == texto


def test_acoes_perigosas_pedem_confirmacao_ou_sao_negadas():
    for acao in ("reescrever_nota", "apagar_nota", "apagar_conversa", "ativar_nuvem"):
        assert REGRAS[acao] == "confirmar"
    for acao in ("executar_comando", "abrir_programa", "ler_senhas"):
        assert REGRAS[acao] == NEGADA
