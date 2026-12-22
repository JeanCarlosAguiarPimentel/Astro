import html
import re
import xml.etree.ElementTree as ET

from astro.formatos import AcaoNegada, Ferramenta, Passo, Resultado

# Uma manchete de cada assunto. O feed geral do G1 às vezes só traz a previsão do tempo de cada cidade.
FEED = "https://g1.globo.com/rss/g1/{}/"
ASSUNTOS = ("brasil", "politica", "economia", "mundo", "tecnologia")
FONTE = "G1"
_MIDIA = "{http://search.yahoo.com/mrss/}"


def _limpar(texto):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", texto or ""))).strip()


def ler_rss(xml, quantas=5):
    if b"<!DOCTYPE" in xml[:2000]:
        raise ValueError("feed inesperado")      # evita truques de XML
    saida = []
    for item in ET.fromstring(xml).iter("item"):
        titulo = _limpar(item.findtext("title"))
        if not titulo or titulo.lower().startswith("previsão do tempo hoje"):
            continue
        descricao = item.findtext("description") or ""
        midia = item.find(_MIDIA + "content")
        foto = midia.get("url") if midia is not None else None
        if not foto:
            achou = re.search(r'<img[^>]+src="([^"]+)"', descricao)
            foto = achou[1] if achou else ""
        resumo = _limpar(item.findtext("{*}subtitle") or item.findtext(_MIDIA + "description") or descricao)
        if len(resumo) > 175:
            resumo = resumo[:175].rsplit(" ", 1)[0] + "…"
        saida.append({"titulo": titulo, "resumo": resumo, "url_imagem": foto, "imagem": None})
        if len(saida) >= quantas:
            break
    return saida


def criar(baixar):
    def ver_noticias():
        lista = []
        for assunto in ASSUNTOS:
            try:
                novas = ler_rss(baixar(FEED.format(assunto)))
            except (OSError, ValueError, ET.ParseError):
                continue                         # um assunto fora do ar não derruba os outros
            vistas = {n["titulo"] for n in lista}
            lista += [n for n in novas if n["titulo"] not in vistas][:1]
        if not lista:
            return Resultado("Não consegui buscar as notícias agora.")
        for n in lista:
            try:
                n["imagem"] = baixar(n["url_imagem"]) if n["url_imagem"] else None
            except (OSError, AcaoNegada):
                pass                             # sem foto, a notícia aparece mesmo assim
        passos = [Passo(f"{n['titulo']}. {n['resumo']}",
                        ("noticia", {"noticias": lista, "i": i, "fonte": FONTE}), "noticias")
                  for i, n in enumerate(lista)]
        passos.append(Passo("", ("resumo_noticias", {"noticias": lista}), "noticias"))
        return Resultado("\n".join(f"{n['titulo']}: {n['resumo']}" for n in lista), passos=passos)

    return [Ferramenta("ver_noticias", "Traz as manchetes de agora do G1.", ver_noticias,
                       espera=("pensando", {"texto": "Buscando notícias..."}))]
