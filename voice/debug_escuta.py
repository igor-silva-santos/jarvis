"""Guarda os últimos áudios em que a escuta falhou, fora do repositório."""

from __future__ import annotations

import os
import wave
from pathlib import Path

import numpy as np

MAX_ARQUIVOS = 3


def pasta_debug() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "jarvis-casa" / "debug"


def _pcm16(audio: np.ndarray) -> bytes:
    dados = np.asarray(audio, dtype=np.float32).reshape(-1)
    preso = np.clip(dados, -1.0, 1.0)
    return (preso * 32767.0).astype(np.int16).tobytes()


def salvar_falha(audio: np.ndarray, taxa: int, pasta: Path | None = None) -> Path | None:
    """Grava o clipe e apaga os mais antigos, para não encher o disco."""
    if audio.size == 0:
        return None
    destino = pasta or pasta_debug()
    destino.mkdir(parents=True, exist_ok=True)
    existentes = sorted(destino.glob("falha-*.wav"), key=lambda p: p.stat().st_mtime)
    while len(existentes) >= MAX_ARQUIVOS:
        existentes.pop(0).unlink(missing_ok=True)
    indice = 1
    usados = {p.name for p in destino.glob("falha-*.wav")}
    while f"falha-{indice}.wav" in usados:
        indice += 1
    caminho = destino / f"falha-{indice}.wav"
    with wave.open(str(caminho), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(int(taxa))
        arquivo.writeframes(_pcm16(audio))
    return caminho
