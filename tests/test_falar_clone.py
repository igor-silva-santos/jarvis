"""Testes do motor clone no fluxo de fala, com o XTTS mockado."""

import sys
import types

import numpy as np

from voice import falar


def test_falar_clone_toca_o_audio_sintetizado(monkeypatch) -> None:
    tocados: list[int] = []
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "clone", "fala_rapida": False})
    monkeypatch.setattr(falar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(
        falar,
        "_sintetizar_clone",
        lambda texto, voz, ritmo: np.zeros(8, dtype=np.float32),
    )
    monkeypatch.setattr(falar, "_tocar", lambda audio, taxa=24000: tocados.append(audio.size))
    falar.falar("Bom dia, senhor.")
    assert tocados == [8]


def test_sintetizar_clone_cai_no_kokoro_se_falhar(monkeypatch) -> None:
    def falha(texto: str, velocidade: float = 1.0):
        raise RuntimeError("sem xtts")

    monkeypatch.setattr("voice.voz_clonada.sintetizar", falha)
    monkeypatch.setattr(
        falar, "_sintetizar", lambda texto, voz, ritmo: np.ones(3, dtype=np.float32)
    )
    audio = falar._sintetizar_clone("Oi.", "pm_santa", 0.92)
    assert audio.tolist() == [1.0, 1.0, 1.0]


def test_aquecer_voz_carrega_o_clone(monkeypatch, capsys) -> None:
    chamadas: list[str] = []
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "clone"})
    monkeypatch.setattr("voice.voz_clonada.aquecer", lambda: chamadas.append("clone"))
    falar.aquecer_voz()
    assert chamadas == ["clone"]
    assert "Voz clonada pronta" in capsys.readouterr().out


def test_aquecer_voz_avisa_quando_o_clone_falha(monkeypatch, capsys) -> None:
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "xtts"})

    def falha() -> None:
        raise RuntimeError("sem amostra")

    monkeypatch.setattr("voice.voz_clonada.aquecer", falha)
    falar.aquecer_voz()
    assert "não aqueceu" in capsys.readouterr().out


def test_argumentos_aceitam_clone(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["falar.py", "bom", "dia", "--clone"])
    args = falar._argumentos()
    assert args.clone is True
    assert args.windows is False


def test_main_clone_pede_o_motor_clone(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(
        falar,
        "_argumentos",
        lambda: types.SimpleNamespace(
            comparar=False,
            texto=["bom", "dia"],
            voz=None,
            velocidade=None,
            windows=False,
            clone=True,
        ),
    )
    monkeypatch.setattr(
        falar,
        "falar",
        lambda texto, voz=None, velocidade=None, motor=None: chamadas.append(motor),
    )
    assert falar.main() == 0
    assert chamadas == ["clone"]
