import json
import unicodedata
import urllib.parse

from astro.formatos import Ferramenta, Resultado


def _descricao(codigo):
    """Traduz o código do tempo (WMO) usado pelo Open-Meteo."""
    if codigo == 0:
        return "Céu limpo", "sol"
    if codigo in (1, 2):
        return "Parcialmente nublado", "parcial"
    if codigo == 3:
        return "Nublado", "nuvem"
    if codigo in (45, 48):
        return "Neblina", "nuvem"
    if codigo in (71, 73, 75, 77, 85, 86):
        return "Neve", "neve"
    if codigo >= 95:
        return "Tempestade", "raio"
    return "Chuva", "chuva"


def _simples(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def escolher_cidade(achados, estado=""):
    """Prefere o estado digitado e, depois, cidades do Brasil."""
    estado = _simples(estado.strip())
    return min(achados, key=lambda c: (bool(estado) and estado not in _simples(c.get("admin1", "")),
                                       c.get("country_code") != "BR"))


def montar(bruto, lugar):
    atual, hora, dia = bruto["current"], bruto["hourly"], bruto["daily"]
    # Primeira hora cheia que ainda não passou.
    inicio = next(i for i, t in enumerate(hora["time"]) if t[:13] >= atual["time"][:13])
    horas = [{"hora": hora["time"][i][11:13] + "h", "temp": round(hora["temperature_2m"][i]),
              "chuva": hora["precipitation_probability"][i] or 0,
              "icone": _descricao(hora["weather_code"][i])[1]} for i in range(inicio, inicio + 5)]
    texto, icone = _descricao(atual["weather_code"])
    return {"lugar": lugar, "temp": round(atual["temperature_2m"]), "sensacao": round(atual["apparent_temperature"]),
            "texto": texto, "icone": icone, "max": round(dia["temperature_2m_max"][0]),
            "min": round(dia["temperature_2m_min"][0]), "chuva": max(h["chuva"] for h in horas), "horas": horas}


def criar(baixar, cidade_padrao):
    def ver_clima(cidade=""):
        cidade = cidade.strip() or cidade_padrao()
        if not cidade:
            return Resultado("Diga a cidade, ou escreva a sua no orquestrador, na aba Geral.")
        nome, _, estado = cidade.partition(",")
        q = urllib.parse.urlencode({"name": nome.strip(), "count": 10, "language": "pt"})
        achados = json.loads(baixar(f"https://geocoding-api.open-meteo.com/v1/search?{q}")).get("results")
        if not achados:
            return Resultado(f"Não achei a cidade {cidade}.")
        c = escolher_cidade(achados, estado)
        q = urllib.parse.urlencode({
            "latitude": c["latitude"], "longitude": c["longitude"], "timezone": "auto", "forecast_days": 2,
            "current": "temperature_2m,apparent_temperature,weather_code",
            "hourly": "temperature_2m,precipitation_probability,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min"})
        d = montar(json.loads(baixar(f"https://api.open-meteo.com/v1/forecast?{q}")),
                   ", ".join(x for x in (c["name"], c.get("admin1")) if x))
        chuva = (f"A chance de chuva nas próximas horas é de até {d['chuva']} por cento." if d["chuva"]
                 else "Não há previsão de chuva nas próximas horas.")
        return Resultado(f"Em {c['name']} faz {d['temp']} graus, {d['texto'].lower()}. Máxima de {d['max']} e mínima "
                         f"de {d['min']}. {chuva}",
                         ("clima", d))

    return [Ferramenta("ver_clima", "Mostra o clima de agora e das próximas horas em uma cidade.", ver_clima,
                       {"cidade": "Nome da cidade, com o estado se souber: 'Campinas, São Paulo'. "
                                  "Deixe vazio para a cidade do usuário."},
                       opcionais=("cidade",), espera=("varredura", {}))]
