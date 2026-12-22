"""COMANDOS PRONTOS: pedidos comuns entendidos sem IA. São grátis, rápidos e funcionam sem modelo."""
import re
import unicodedata


def simplificar(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


# (ação, padrão, nome do argumento). A ordem importa: a primeira que casar vence.
REGRAS = [
    ("parar", r"^(para|pare|parar|cancela|cancelar|silencio|chega|deixa pra la)$", None),
    ("nova_conversa", r"^(nova conversa|comeca\w* (uma )?nova conversa)$", None),
    ("lembrar", r"^(?:lembr\w+(?: se)?|guard\w+|memoriz\w+|anot\w+) que (?P<alvo>.+)$", "fato"),
    ("adicionar_tarefa", r"^(?:adicion\w+|anot\w+|cri(?:a|e|ar)|coloc\w+) (?:(?:uma|a) )?(?:nova )?tarefa "
                         r"(?:(?:de|para|pra) )?(?P<alvo>.+)$", "texto"),
    ("adicionar_tarefa", r"^me lembr\w+ (?:de |que )?(?P<alvo>.+)$", "texto"),
    ("concluir_tarefa", r"^(?:conclu\w+|termin\w+|finaliz\w+) (?:a )?tarefa (?:de )?(?P<alvo>.+)$", "trecho"),
    ("resumo", r"^(bom dia|boa tarde|boa noite)( astro)?$|resumo do (meu )?dia|^meu resumo$", None),
    ("listar_tarefas", r"^(?:quais|mostr\w+|ver|le\w*|list\w*) .*\b(?:tarefas|afazeres)$"
                       r"|^(?:(?:as )?minhas )?tarefas$", None),
    ("buscar_notas", r"^(?:procur\w+|busc\w+|ache|acha) (?:nas|em) (?:minhas )?notas (?:sobre |por )?(?P<alvo>.+)$",
     "assunto"),
    ("ver_hora", r"^que horas sao( agora)?$|^que dia e hoje$|^horas$", None),
    ("ver_clima", r"^(?:(?:como (?:esta|ta|vai estar)|qual|ver|mostr\w+) )?(?:o |a |e o |e a )?"
                  r"(?:clima|previsao(?: do tempo)?|temperatura|tempo)(?: (?:em|de|para) (?P<alvo>[\w ]+?))?"
                  r"(?: hoje| agora)?$", "cidade"),
    ("ver_clima", r"^vai chover(?: em (?P<alvo>[\w ]+?))?(?: hoje| agora)?$", "cidade"),
    ("ver_noticias", r"^(?:(?:quais|mostr\w+|ver|le\w*|me|as) .*)?\b(?:noticias|manchetes)(?: (?:do dia|de hoje))?$",
     None),
    # Fora das regras de segurança: responde na hora, sem deixar o modelo fingir que fez.
    ("abrir_programa", r"^abr\w+ (?!.*\bnotas?\b)(?P<alvo>.+)$", "programa"),
    ("controlar_musica", r"^(?:toca|toque|tocar|pausa|pausar) (?P<alvo>.*\bmusicas?\b.*|.*\bspotify\b.*)$", "musica"),
]


def entender(frase):
    """Devolve (ação, argumentos), ou (None, {}) quando o pedido precisa do modelo."""
    limpa = re.sub(r"^(por favor|voce pode|pode) | por favor$", "", simplificar(frase))
    for acao, padrao, argumento in REGRAS:
        m = re.search(padrao, limpa)
        if m:
            alvo = (m.groupdict().get("alvo") or "").strip()
            return acao, {argumento: _original(alvo, frase)} if argumento and alvo else {}
    return None, {}


def _original(alvo, frase):
    """'enviar relatorio' vira 'enviar relatório': copia as palavras como foram ditas."""
    pares = []
    for palavra in frase.split():
        pares += [(s, palavra) for s in simplificar(palavra).split()]
    alvo_p = alvo.split()
    for i in range(len(pares) - len(alvo_p), -1, -1):
        if [s for s, _ in pares[i:i + len(alvo_p)]] == alvo_p:
            escolhidas = []
            for _, p in pares[i:i + len(alvo_p)]:
                if not escolhidas or escolhidas[-1] is not p:
                    escolhidas.append(p)
            return " ".join(escolhidas).strip(" .,;:!?\"'")
    return alvo
