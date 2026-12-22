"""REDE: a única porta das ferramentas para a internet. Só passam os sites da lista."""
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from astro.formatos import AcaoNegada

SITES = {"api.open-meteo.com", "geocoding-api.open-meteo.com", "g1.globo.com"}
FINAIS = (".glbimg.com",)                      # fotos das notícias do G1


def conferir(url):
    """Não faz nada se o endereço está na lista; levanta AcaoNegada para todo o resto."""
    try:
        u = urlsplit(url)
        host, porta = (u.hostname or "").lower(), u.port
    except ValueError:
        raise AcaoNegada("Endereço inválido.") from None
    if u.username or u.password:
        raise AcaoNegada("Endereço com usuário embutido não é permitido.")
    if u.scheme == "https" and porta in (None, 443) and (host in SITES or host.endswith(FINAIS)):
        return
    raise AcaoNegada(f"O site {host or url} não está na lista permitida.")


class _SemDesvio(urllib.request.HTTPRedirectHandler):
    """Um site permitido pode redirecionar para outro lugar; o destino também é conferido."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        conferir(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def baixar(url, limite=8_000_000, tempo=12):
    """Baixa `url`. As ferramentas só leem: não há como enviar um arquivo ou texto por aqui."""
    conferir(url)
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (assistente pessoal)"})
    with urllib.request.build_opener(_SemDesvio()).open(pedido, timeout=tempo) as r:
        corpo = r.read(limite + 1)
    if len(corpo) > limite:
        raise OSError("resposta grande demais")
    return corpo
