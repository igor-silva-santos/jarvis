"""Som baixo contínuo enquanto o modelo processa (estilo assistente)."""

from __future__ import annotations

import threading

import numpy as np

from voice.config_audio import carregar
from voice.dispositivos import indice_saida

_parar = threading.Event()
_thread: threading.Thread | None = None


def _ativo() -> bool:
    cfg = carregar()
    valor = cfg.get("som_pensando", True)
    if isinstance(valor, bool):
        return valor
    return str(valor).lower() in {"1", "true", "sim", "yes"}


def _volume() -> float:
    cfg = carregar()
    try:
        return float(cfg.get("volume_som_pensando", 0.07))
    except (TypeError, ValueError):
        return 0.07


def iniciar() -> None:
    global _thread
    if not _ativo() or (_thread and _thread.is_alive()):
        return
    _parar.clear()
    _thread = threading.Thread(target=_loop, daemon=True)
    _thread.start()


def parar() -> None:
    _parar.set()
    if _thread:
        _thread.join(timeout=1.0)


def _loop() -> None:
    import sounddevice as sd

    taxa = 22050
    volume = _volume()
    saida = indice_saida()
    fase = 0.0
    try:
        with sd.OutputStream(
            samplerate=taxa,
            channels=1,
            dtype="float32",
            device=saida,
        ) as stream:
            while not _parar.is_set():
                quadros = int(taxa * 0.06)
                t = np.arange(quadros, dtype=np.float64) / taxa
                pulso = 0.55 + 0.45 * np.sin(2 * np.pi * 1.1 * (fase + t))
                onda = pulso * (
                    0.55 * np.sin(2 * np.pi * 88.0 * t + fase)
                    + 0.35 * np.sin(2 * np.pi * 132.0 * t + fase * 1.2)
                    + 0.1 * np.sin(2 * np.pi * 220.0 * t + fase * 0.7)
                )
                fase += quadros / taxa
                amostra = (volume * onda).astype(np.float32).reshape(-1, 1)
                stream.write(amostra)
    except Exception:
        return
