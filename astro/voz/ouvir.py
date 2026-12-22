"""OUVIR: grava uma frase do microfone e transcreve com o faster-whisper."""
import time
from collections import deque

import numpy as np

TAXA = 16000
BLOCO = 480            # 30 milissegundos


def microfones():
    """Nomes dos microfones que o PC oferece, sem repetir."""
    import sounddevice as sd
    return list(dict.fromkeys(d["name"] for d in sd.query_devices() if d["max_input_channels"] > 0))


def _abrir(nome):
    import sounddevice as sd
    aparelho = None
    if nome:
        aparelho = next((i for i, d in enumerate(sd.query_devices())
                         if d["name"] == nome and d["max_input_channels"] > 0), None)
    return sd.InputStream(samplerate=TAXA, channels=1, dtype="float32", blocksize=BLOCO, device=aparelho)


class Ouvido:
    def __init__(self, pasta_modelos, ao_medir_volume=lambda v: None):
        self.pasta, self.ao_medir_volume = pasta_modelos, ao_medir_volume
        self._modelo, self._tamanho = None, ""

    def carregar(self, tamanho):
        if self._modelo is None or self._tamanho != tamanho:
            from faster_whisper import WhisperModel
            # local_files_only: só usa o que a instalação baixou, nunca a internet.
            self._modelo = WhisperModel(tamanho, device="cpu", compute_type="int8",
                                        download_root=str(self.pasta / "ouvir"), local_files_only=True)
            self._tamanho = tamanho

    def gravar(self, cancelar, microfone="", espera=7.0, maximo=20.0, abrir=_abrir):
        """Espera alguém falar e grava até perto de 1 segundo de silêncio. Devolve o áudio ou None."""
        antes = deque(maxlen=12)       # guarda ~0,4 s antes da fala, para não cortar o começo
        ruidos = deque(maxlen=50)
        fala, silencio, comecou, inicio = [], 0, False, time.monotonic()
        with abrir(microfone) as mic:
            while not cancelar.is_set():
                bloco = mic.read(BLOCO)[0][:, 0].copy()
                volume = float(np.sqrt(np.mean(bloco ** 2)))
                self.ao_medir_volume(volume)
                # O limite se ajusta ao barulho do ambiente.
                limite = max(0.008, 2.8 * float(np.median(ruidos))) if ruidos else 0.012
                if not comecou:
                    antes.append(bloco)
                    if volume > limite:
                        comecou, fala, inicio = True, list(antes), time.monotonic()
                    else:
                        ruidos.append(volume)
                        if time.monotonic() - inicio > espera:
                            return None
                    continue
                fala.append(bloco)
                silencio = silencio + 1 if volume < limite else 0
                if silencio > 30 or time.monotonic() - inicio > maximo:
                    # Estalos muito curtos não são fala.
                    return np.concatenate(fala) if len(fala) - silencio > 18 else None
        return None

    def transcrever(self, audio, dica=""):
        partes, _ = self._modelo.transcribe(audio, language="pt", beam_size=3, vad_filter=True,
                                            condition_on_previous_text=False, initial_prompt=dica or None)
        return " ".join(p.text.strip() for p in partes).strip()
