import json

import pytest

from astro.modelos.falso import ModeloFalso
from astro.nucleo.orquestrador import Orquestrador
from astro.seguranca import rede

RSS = """<rss><channel><item><title>Manchete de {0}</title><description>Resumo de {0}</description></item>
</channel></rss>"""


def internet_falsa(url, dados=None, limite=0, tempo=0):
    """Responde como os sites de verdade, sem usar a internet. Ainda passa pela lista de sites."""
    rede.conferir(url)
    if "geocoding" in url:
        return json.dumps({"results": [
            {"name": "Campinas", "admin1": "São Paulo", "country_code": "BR", "latitude": -22.9, "longitude": -47}
        ]}).encode()
    if "forecast" in url:
        horas = [f"2026-12-22T{h:02}:00" for h in range(24)]
        return json.dumps({
            "current": {"time": "2026-12-22T10:15", "temperature_2m": 25.4, "apparent_temperature": 26, "weather_code": 3},
            "hourly": {"time": horas, "temperature_2m": [25] * 24, "precipitation_probability": [40] * 24,
                       "weather_code": [61] * 24},
            "daily": {"temperature_2m_max": [30], "temperature_2m_min": [19]}}).encode()
    return RSS.format(url.rstrip("/").split("/")[-1]).encode()


@pytest.fixture
def criar(tmp_path):
    """Abre um Astro em uma pasta temporária, com o modelo que o teste escolher."""
    abertos = []

    def fazer(modelo=None, **mais):
        modelo = modelo or ModeloFalso()
        orq = Orquestrador(tmp_path, criar_modelo=lambda cfg: modelo, baixar=mais.get("baixar", internet_falsa))
        abertos.append(orq)
        return orq
    yield fazer
    for orq in abertos:
        orq.fechar()


def falas(orq, frase):
    return [p.texto for p in orq.atender(frase) if p.texto]
