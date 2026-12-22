"""INSTALAR A VOZ: baixa uma única vez os modelos de ouvir e falar.

É o único momento em que a voz usa a internet (site huggingface.co). Depois disso,
o Astro ouve e fala com a internet desligada.
"""
import os


def instalar(pasta_modelos, ouvido, vozes):
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    from faster_whisper import WhisperModel
    from piper_tts.download_voices import download_voice
    falar, ouvir = pasta_modelos / "falar", pasta_modelos / "ouvir"
    falar.mkdir(parents=True, exist_ok=True)
    for voz in vozes:
        print(f"Baixando a voz {voz}...")
        download_voice(voz, falar)
    print(f"Baixando o modelo de ouvir ({ouvido})...")
    WhisperModel(ouvido, device="cpu", compute_type="int8", download_root=str(ouvir))
    print("Pronto! A voz já funciona sem internet.")
