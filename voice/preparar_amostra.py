"""Limpa a amostra da voz clonada: corta silêncio, tira grave demais e normaliza."""

from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

TAXA = 22050
FILTRO_FFMPEG = "highpass=f=70,afftdn=nr=10:nf=-25,loudnorm=I=-16:TP=-1.5:LRA=11"
PICO_ALVO = 0.89
LIMIAR_SILENCIO = 0.015


def caminho_preparada(origem: Path) -> Path:
    if origem.stem.endswith("_xtts"):
        return origem
    return origem.with_name(f"{origem.stem}_xtts.wav")


def preparar(origem: Path) -> Path:
    destino = caminho_preparada(origem)
    if destino != origem and _atualizada(origem, destino):
        return destino
    if _ffmpeg(origem, destino):
        return destino
    _numpy(origem, destino)
    return destino


def _atualizada(origem: Path, destino: Path) -> bool:
    return destino.is_file() and destino.stat().st_mtime >= origem.stat().st_mtime


def _ffmpeg(origem: Path, destino: Path) -> bool:
    exe = shutil.which("ffmpeg")
    if not exe:
        return False
    destino.parent.mkdir(parents=True, exist_ok=True)
    comando = [
        exe,
        "-y",
        "-i",
        str(origem),
        "-af",
        FILTRO_FFMPEG,
        "-ac",
        "1",
        "-ar",
        str(TAXA),
        str(destino),
    ]
    try:
        subprocess.run(comando, check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    return destino.is_file() and destino.stat().st_size > 44


def _numpy(origem: Path, destino: Path) -> None:
    audio, taxa = _ler(origem)
    audio = _aparar(audio)
    audio = _normalizar(audio)
    _gravar(destino, audio, taxa)


def _ler(caminho: Path) -> tuple[np.ndarray, int]:
    import soundfile as sf

    dados, taxa = sf.read(str(caminho), dtype="float32", always_2d=True)
    mono = np.mean(dados, axis=1)
    return np.asarray(mono, dtype=np.float32), int(taxa)


def _aparar(audio: np.ndarray) -> np.ndarray:
    ativos = np.flatnonzero(np.abs(audio) >= LIMIAR_SILENCIO)
    if ativos.size == 0:
        return audio
    margem = min(int(0.05 * TAXA), int(ativos[0]), int(audio.size - ativos[-1] - 1))
    inicio = max(int(ativos[0]) - margem, 0)
    fim = min(int(ativos[-1]) + margem + 1, int(audio.size))
    return audio[inicio:fim]


def _normalizar(audio: np.ndarray) -> np.ndarray:
    pico = float(np.max(np.abs(audio))) if audio.size else 0.0
    if pico <= 0:
        return audio
    return np.clip(audio * (PICO_ALVO / pico), -1.0, 1.0).astype(np.float32)


def _gravar(caminho: Path, audio: np.ndarray, taxa: int) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(np.asarray(audio, dtype=np.float32).reshape(-1), -1.0, 1.0)
    ints = (pcm * 32767.0).astype(np.int16)
    with wave.open(str(caminho), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(int(taxa))
        arquivo.writeframes(ints.tobytes())
