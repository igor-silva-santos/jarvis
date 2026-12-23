"""Testes da limpeza da amostra de voz, sem FFmpeg real."""

import wave
from pathlib import Path

import numpy as np
import pytest

from voice import preparar_amostra


def _wav(caminho: Path, audio: np.ndarray, taxa: int = 22050) -> None:
    pcm = np.clip(audio, -1.0, 1.0)
    ints = (pcm * 32767.0).astype(np.int16)
    with wave.open(str(caminho), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(taxa)
        arquivo.writeframes(ints.tobytes())


def test_caminho_preparada_acrescenta_sufixo(tmp_path: Path) -> None:
    origem = tmp_path / "amostra.wav"
    assert preparar_amostra.caminho_preparada(origem) == tmp_path / "amostra_xtts.wav"
    ja = tmp_path / "amostra_xtts.wav"
    assert preparar_amostra.caminho_preparada(ja) == ja


def test_preparar_sem_ffmpeg_normaliza_e_apara(monkeypatch, tmp_path: Path) -> None:
    origem = tmp_path / "amostra.wav"
    silencio = np.zeros(2205, dtype=np.float32)
    fala = np.full(4410, 0.2, dtype=np.float32)
    _wav(origem, np.concatenate([silencio, fala, silencio]))
    monkeypatch.setattr(preparar_amostra.shutil, "which", lambda nome: None)
    destino = preparar_amostra.preparar(origem)
    assert destino == tmp_path / "amostra_xtts.wav"
    with wave.open(str(destino), "rb") as arquivo:
        assert arquivo.getnchannels() == 1
        assert arquivo.getframerate() == 22050
        quadros = arquivo.getnframes()
        bruto = np.frombuffer(arquivo.readframes(quadros), dtype=np.int16)
    audio = bruto.astype(np.float32) / 32767.0
    assert quadros < 2205 + 4410 + 2205
    assert float(np.max(np.abs(audio))) == pytest.approx(0.89, abs=0.01)


def test_preparar_reusa_arquivo_mais_novo(monkeypatch, tmp_path: Path) -> None:
    origem = tmp_path / "amostra.wav"
    destino = tmp_path / "amostra_xtts.wav"
    _wav(origem, np.ones(100, dtype=np.float32) * 0.1)
    destino.write_bytes(b"RIFF")
    origem.touch()
    destino.touch()
    chamadas: list[str] = []
    monkeypatch.setattr(
        preparar_amostra,
        "_ffmpeg",
        lambda origem, destino: chamadas.append("ffmpeg") or True,
    )
    assert preparar_amostra.preparar(origem) == destino
    assert chamadas == []


def test_ffmpeg_e_usado_quando_existe(monkeypatch, tmp_path: Path) -> None:
    origem = tmp_path / "amostra.wav"
    _wav(origem, np.ones(200, dtype=np.float32) * 0.1)

    def falso_ffmpeg(origem: Path, destino: Path) -> bool:
        destino.write_bytes(b"RIFFWAV")
        return True

    monkeypatch.setattr(preparar_amostra, "_ffmpeg", falso_ffmpeg)
    destino = preparar_amostra.preparar(origem)
    assert destino.read_bytes() == b"RIFFWAV"
