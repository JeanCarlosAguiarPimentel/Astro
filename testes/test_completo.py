"""Testes com os modelos de verdade. Baixam arquivos grandes, então só rodam quando pedidos:

    ASTRO_TESTAR_VOZ=1    fala com o Piper e confere se o faster-whisper entende
    ASTRO_TESTAR_OLLAMA=1 conversa com o modelo local (o Ollama precisa estar aberto)
"""
import os

import pytest

from conftest import falas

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


@pytest.mark.skipif(not os.environ.get("ASTRO_TESTAR_OLLAMA"), reason="só quando pedido")
def test_conversa_com_o_modelo_local(criar):
    from astro.nucleo.orquestrador import criar_modelo
    from astro.seguranca import rede
    orq = criar(baixar=rede.baixar)
    orq._criar_modelo = criar_modelo
    print(orq.testar_modelo(orq.cfg))
    falas(orq, "lembre que meu cachorro se chama Thor")
    resposta = falas(orq, "Qual é o nome do meu cachorro?")
    print(resposta)
    assert "thor" in " ".join(resposta).lower()
    resposta = falas(orq, "Preciso não esquecer de comprar ração. Coloque isso na minha lista de tarefas, por favor.")
    print(resposta, orq.cofre.tarefas(), orq.banco.acoes())
    assert any("ração" in t.lower() for t in orq.cofre.tarefas())
