"""Aquecimento da voz e atalho rápido do Windows."""

import numpy as np

from voice import falar


def test_aquecer_voz_nao_faz_nada_no_motor_windows(monkeypatch) -> None:
    chamadas: list[str] = []
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "windows"})
    monkeypatch.setattr(falar, "_kokoro", lambda *a: chamadas.append("kokoro"))
    monkeypatch.setattr("voice.fala_windows.aquecer", lambda: chamadas.append("windows"))
    falar.aquecer_voz()
    assert chamadas == ["windows"]


def test_aquecer_voz_pula_kokoro_com_fala_rapida(monkeypatch, capsys) -> None:
    chamadas: list[str] = []
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "kokoro", "fala_rapida": True})
    monkeypatch.setattr(falar, "_kokoro", lambda *a: chamadas.append("kokoro"))
    monkeypatch.setattr("voice.fala_windows.aquecer", lambda: chamadas.append("windows"))
    falar.aquecer_voz()
    assert chamadas == ["windows"]
    assert "Fala rápida ligada" in capsys.readouterr().out


def test_aquecer_voz_carrega_o_kokoro(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        falar,
        "carregar",
        lambda: {
            "motor": "kokoro",
            "voz": "pm_santa",
            "velocidade": 0.9,
            "fala_rapida": False,
        },
    )
    monkeypatch.setattr(
        falar, "_kokoro", lambda texto, voz, velocidade: np.zeros(4, dtype=np.float32)
    )
    falar.aquecer_voz()
    assert "Kokoro pronta" in capsys.readouterr().out


def test_aquecer_voz_avisa_quando_falha(monkeypatch, capsys) -> None:
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "kokoro", "fala_rapida": False})

    def falha(*args):
        raise RuntimeError("sem modelo")

    monkeypatch.setattr(falar, "_kokoro", falha)
    falar.aquecer_voz()
    assert "não aqueceu" in capsys.readouterr().out


def test_fala_rapida_no_loop_nao_forca_kokoro(monkeypatch) -> None:
    usados: list[str] = []
    monkeypatch.setattr(
        falar,
        "carregar",
        lambda: {"fala_rapida": True, "limite_fala_rapida": 280, "motor": "kokoro"},
    )
    monkeypatch.setattr(falar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(falar, "_falar_windows", lambda texto, **_k: usados.append(texto))
    falar.falar("São quinze horas, senhor.", rapido=None)
    assert usados == ["São quinze horas, senhor."]


def test_markdown_nao_vai_para_a_voz_do_windows(monkeypatch) -> None:
    usados: list[str] = []
    monkeypatch.setattr(
        falar,
        "carregar",
        lambda: {"fala_rapida": True, "limite_fala_rapida": 280, "motor": "kokoro"},
    )
    monkeypatch.setattr(falar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(falar, "_falar_windows", lambda texto, **_k: usados.append(texto))
    falar.falar("**Quarta-feira**, às **15:30**.", rapido=None)
    assert usados == ["Quarta-feira, às 15:30."]
