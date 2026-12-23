"""Fluxo contínuo do microfone, sem aparelho real."""

import sys
import types

import numpy as np

from voice import captura


def test_abrir_fluxo_devolve_none_quando_o_driver_falha(monkeypatch) -> None:
    monkeypatch.setattr(captura, "_canais_entrada", lambda entrada: 1)

    def falhar(*_a, **_k):
        raise RuntimeError("sem microfone")

    monkeypatch.setattr(captura, "FluxoMicrofone", falhar)
    assert captura.abrir_fluxo(0, 0.12) is None


def test_fluxo_converte_estereo_em_mono(monkeypatch) -> None:
    recebidos: list[np.ndarray] = []

    class StreamFalso:
        def __init__(self, **kwargs):
            self.callback = kwargs["callback"]

        def start(self):
            bloco = np.array([[0.2, 0.4], [0.0, 1.0]], dtype=np.float32)
            self.callback(bloco, 2, None, None)

        def stop(self):
            return None

        def close(self):
            return None

    monkeypatch.setattr(captura, "_taxa_nativa", lambda entrada: 16000)
    monkeypatch.setitem(
        sys.modules,
        "sounddevice",
        types.SimpleNamespace(InputStream=StreamFalso),
    )
    fluxo = captura.FluxoMicrofone(0, 2, 0.12)
    recebidos.append(fluxo.ler(timeout=0.2))
    fluxo.fechar()
    assert np.allclose(recebidos[0], [0.3, 0.5])
