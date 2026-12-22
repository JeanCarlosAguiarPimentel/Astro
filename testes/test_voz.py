import threading

import pytest

np = pytest.importorskip("numpy")
from astro.voz.ouvir import BLOCO, Ouvido  # noqa: E402


class MicFalso:
    """Entrega os volumes pedidos, um bloco de 30 ms por vez; depois, silêncio."""

    def __init__(self, volumes):
        self.volumes = list(volumes)

    def __call__(self, nome):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def read(self, n):
        v = self.volumes.pop(0) if self.volumes else 0.001
        return np.full((BLOCO, 1), v, dtype="float32"), False


def gravar(volumes, tmp_path, **k):
    return Ouvido(tmp_path).gravar(threading.Event(), abrir=MicFalso(volumes), **k)


def test_grava_ate_o_silencio(tmp_path):
    audio = gravar([0.001] * 20 + [0.2] * 40, tmp_path)
    assert 40 * BLOCO <= len(audio) <= 90 * BLOCO


def test_estalo_curto_nao_e_fala(tmp_path):
    assert gravar([0.001] * 20 + [0.5] * 2, tmp_path) is None


def test_silencio_e_cancelamento(tmp_path):
    assert gravar([], tmp_path, espera=0.01) is None
    parar = threading.Event()
    parar.set()
    assert Ouvido(tmp_path).gravar(parar, abrir=MicFalso([])) is None
