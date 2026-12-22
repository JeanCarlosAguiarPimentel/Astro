"""REDE: a única porta das ferramentas para a internet. Só passam os sites da lista."""
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from astro.formatos import AcaoNegada

SITES = {"api.open-meteo.com", "geocoding-api.open-meteo.com", "g1.globo.com"}
FINAIS = (".glbimg.com",)                      # fotos das notícias do G1
OLLAMA = ("127.0.0.1", 11434)                  # o modelo que roda no próprio PC


def conferir(url):
    """Devolve "local" ou "site"; levanta AcaoNegada para todo o resto."""
    try:
        u = urlsplit(url)
        host, porta = (u.hostname or "").lower(), u.port
    except ValueError:
        raise AcaoNegada("Endereço inválido.") from None
    if u.username or u.password:
        raise AcaoNegada("Endereço com usuário embutido não é permitido.")
    if u.scheme == "http" and (host, porta) == OLLAMA:
        return "local"
    if u.scheme == "https" and porta in (None, 443) and (host in SITES or host.endswith(FINAIS)):
        return "site"
    raise AcaoNegada(f"O site {host or url} não está na lista permitida.")


class _SemDesvio(urllib.request.HTTPRedirectHandler):
    """Um site permitido pode redirecionar para outro lugar; o destino também é conferido."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if conferir(newurl) != conferir(req.full_url):
            raise AcaoNegada("Redirecionamento não permitido.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def baixar(url, dados=None, limite=8_000_000, tempo=12):
    """Baixa `url`. Com `dados` (bytes JSON), envia por POST, e só para o modelo local."""
    tipo = conferir(url)
    if dados is not None and tipo != "local":
        raise AcaoNegada("As ferramentas não enviam dados para sites.")
    pecas = [_SemDesvio()]
    if tipo == "local":
        pecas.append(urllib.request.ProxyHandler({}))   # nunca sai do PC por um proxy
    pedido = urllib.request.Request(url, data=dados, headers={
        "User-Agent": "Mozilla/5.0 (assistente pessoal)", "Content-Type": "application/json"})
    with urllib.request.build_opener(*pecas).open(pedido, timeout=tempo) as r:
        corpo = r.read(limite + 1)
    if len(corpo) > limite:
        raise OSError("resposta grande demais")
    return corpo
