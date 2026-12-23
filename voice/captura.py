"""Fluxo contínuo do microfone: evita perder sílabas entre um bloco e outro."""

from __future__ import annotations

import queue
from typing import Any

import numpy as np

from voice.gravacao import _canais_entrada, _mono, _taxa_nativa


class FluxoMicrofone:
    """Lê o microfone em fluxo contínuo, na taxa nativa do aparelho."""

    def __init__(self, entrada: int | None, canais: int, bloco_segundos: float) -> None:
        import sounddevice as sd

        self.taxa_nativa = _taxa_nativa(entrada)
        self._bloco = max(1, int(round(bloco_segundos * self.taxa_nativa)))
        self._fila: queue.Queue[np.ndarray] = queue.Queue()
        self._stream = sd.InputStream(
            samplerate=self.taxa_nativa,
            channels=canais,
            dtype="float32",
            device=entrada,
            blocksize=self._bloco,
            callback=self._receber,
        )
        self._stream.start()

    def _receber(self, indata: Any, frames: int, tempo: Any, status: Any) -> None:
        del frames, tempo, status
        self._fila.put(_mono(np.asarray(indata, dtype=np.float32)))

    def ler(self, timeout: float = 1.5) -> np.ndarray:
        try:
            return self._fila.get(timeout=timeout)
        except queue.Empty:
            return np.zeros(self._bloco, dtype=np.float32)

    def fechar(self) -> None:
        try:
            self._stream.stop()
        finally:
            self._stream.close()


def abrir_fluxo(
    entrada: int | None,
    bloco_segundos: float,
) -> FluxoMicrofone | None:
    """Abre o fluxo contínuo. Sem aparelho ou driver, devolve None e a escuta usa blocos."""
    try:
        canais = _canais_entrada(entrada)
        return FluxoMicrofone(entrada, canais, bloco_segundos)
    except Exception:
        return None
