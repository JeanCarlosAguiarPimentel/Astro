"""Testes com os modelos de verdade. Baixam arquivos grandes, então só rodam quando pedidos:

    ASTRO_TESTAR_VOZ=1    fala com o Piper e confere se o faster-whisper entende
"""
import os

import pytest

FRASE = "Bom dia, quais são as minhas tarefas de hoje?"


@pytest.mark.skipif(not os.environ.get("ASTRO_TESTAR_VOZ"), reason="só quando pedido")
def test_o_que_o_astro_fala_ele_mesmo_entende(tmp_path):
    import numpy as np
    from astro.nucleo.configuracao import PADRAO, VOZES
    from astro.voz.falar import Fala
    from astro.voz.instalar import instalar
    from astro.voz.ouvir import TAXA, Ouvido
    instalar(tmp_path, PADRAO["voz"]["ouvido"], VOZES)
    os.environ["HF_HUB_OFFLINE"] = "1"
    fala, ouvido = Fala(tmp_path), Ouvido(tmp_path)
    ouvido.carregar(PADRAO["voz"]["ouvido"])
    for voz in VOZES:
        assert fala.instalada(voz)
        partes = list(fala._carregar(voz).synthesize(FRASE))
        som, taxa = np.concatenate([p.audio_float_array for p in partes]), partes[0].sample_rate
        tempos = np.arange(0, len(som) / taxa, 1 / TAXA)
        som = np.interp(tempos, np.arange(len(som)) / taxa, som).astype("float32")
        texto = ouvido.transcrever(som, "Astro")
        print(voz, "->", texto)
        assert "tarefas" in texto.lower()
