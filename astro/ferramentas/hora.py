from datetime import datetime

from astro.formatos import Ferramenta, Resultado

DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]


def por_extenso(d):
    return f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"


def ver_hora():
    d = datetime.now()
    dia, data = por_extenso(d).split(", ")
    return Resultado(f"São {d:%H:%M}, {dia}, {data}.",
                     ("relogio", {"dia_semana": dia, "data": data, "hora": f"{d:%H:%M}", "h": d.hour, "m": d.minute}))


def criar():
    return [Ferramenta("ver_hora", "Diz a hora, o dia da semana e a data de agora.", ver_hora)]
