"""FALAR: transforma texto em voz com o Piper e toca no alto-falante."""
import threading
import time


class Fala:
    def __init__(self, pasta_modelos):
        self.pasta = pasta_modelos / "falar"
        self.parar = threading.Event()
        self._voz, self._nome = None, ""

    def instalada(self, nome):
        return (self.pasta / f"{nome}.onnx").is_file() and (self.pasta / f"{nome}.onnx.json").is_file()

    def _carregar(self, nome):
        if self._voz is None or self._nome != nome:
            import onnxruntime
            onnxruntime.disable_telemetry_events()
            from piper_tts import PiperVoice
            self._voz, self._nome = PiperVoice.load(self.pasta / f"{nome}.onnx"), nome
        return self._voz

    def dizer(self, texto, voz, velocidade=1.0, volume=1.0):
        """Fala e só volta no fim, ou assim que `parar` for acionado (quem chama limpa o aviso antes)."""
        from piper_tts import SynthesisConfig
        import sounddevice as sd
        ajustes = SynthesisConfig(length_scale=1 / velocidade, volume=volume)
        # Uma frase por vez: começa a falar antes de gerar o texto inteiro.
        for parte in self._carregar(voz).synthesize(texto, ajustes):
            if self.parar.is_set():
                return
            sd.play(parte.audio_float_array, parte.sample_rate)
            fim = time.monotonic() + len(parte.audio_float_array) / parte.sample_rate + 0.12
            while time.monotonic() < fim:
                if self.parar.wait(0.04):
                    sd.stop()
                    return
