"""Testes da gravação da amostra, sem microfone real."""

import sys
import wave
from pathlib import Path

import numpy as np
import pytest

from voice import gravar_amostra


def test_salvar_wav_grava_mono_pcm(tmp_path: Path) -> None:
    caminho = tmp_path / "pasta" / "amostra.wav"
    gravar_amostra.salvar_wav(caminho, np.array([0.0, 0.5, -0.5], dtype=np.float32), taxa=22050)
    with wave.open(str(caminho), "rb") as arquivo:
        assert arquivo.getnchannels() == 1
        assert arquivo.getsampwidth() == 2
        assert arquivo.getframerate() == 22050
        assert arquivo.getnframes() == 3


def test_gravar_amostra_salva_e_avisa_o_yaml(monkeypatch, tmp_path: Path, capsys) -> None:
    destino = tmp_path / "amostra.wav"
    monkeypatch.setattr(
        gravar_amostra,
        "gravar",
        lambda segundos, taxa=22050: np.full(int(segundos * taxa), 0.2, dtype=np.float32),
    )
    saida = gravar_amostra.gravar_amostra(segundos=1.0, destino=destino, taxa=22050)
    assert saida == destino
    assert destino.is_file()
    texto = capsys.readouterr().out
    assert "motor: clone" in texto
    assert str(destino) in texto


def test_gravar_amostra_recusa_silencio(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        gravar_amostra,
        "gravar",
        lambda segundos, taxa=22050: np.zeros(100, dtype=np.float32),
    )
    with pytest.raises(RuntimeError):
        gravar_amostra.gravar_amostra(segundos=1.0, destino=tmp_path / "mudo.wav")


def test_gravar_amostra_avisa_volume_baixo(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(
        gravar_amostra,
        "gravar",
        lambda segundos, taxa=22050: np.full(200, 0.02, dtype=np.float32),
    )
    gravar_amostra.gravar_amostra(segundos=1.0, destino=tmp_path / "baixo.wav")
    assert "volume ficou baixo" in capsys.readouterr().out


def test_main_sucesso_e_falha(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        ["gravar_amostra.py", "--segundos", "2", "--saida", str(tmp_path / "a.wav")],
    )
    monkeypatch.setattr(
        gravar_amostra,
        "gravar_amostra",
        lambda segundos, destino=None: destino,
    )
    assert gravar_amostra.main() == 0

    def falha(segundos, destino=None):
        raise RuntimeError("mic")

    monkeypatch.setattr(gravar_amostra, "gravar_amostra", falha)
    assert gravar_amostra.main() == 1
