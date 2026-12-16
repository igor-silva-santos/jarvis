"""Testes das legendas."""

import sys
from pathlib import Path

from voice import legenda
from voice.legenda import mostrar, mostrar_metricas


def test_mostrar_nao_explode_com_texto_vazio(capsys) -> None:
    mostrar("JARVIS", "   ")
    assert capsys.readouterr().out == ""


def test_metricas_aparecem_no_console(capsys) -> None:
    mostrar_metricas(1.2, 3.4, 2.0, 6.6)
    saida = capsys.readouterr().out
    assert "Ouvir: 2.0 s" in saida
    assert "IA: 1.2 s" in saida
    assert "Voz: 3.4 s" in saida
    assert "Total: 6.6 s" in saida


def test_pasta_legenda_no_windows(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    assert legenda.pasta_legenda().parts[-3:] == ("AppData", "Local", "jarvis-casa")


def test_pasta_legenda_fora_do_windows(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    assert legenda.pasta_legenda().parts[-3:] == (".local", "share", "jarvis-casa")


def test_mostrar_grava_no_arquivo(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(legenda, "pasta_legenda", lambda: tmp_path)
    mostrar("jarvis", "  Bom   dia\n senhor  ")
    console = capsys.readouterr().out
    assert "JARVIS" in console
    assert "Bom dia senhor" in console
    linha = (tmp_path / "legenda-atual.txt").read_text(encoding="utf-8").strip()
    assert "| JARVIS | Bom dia senhor" in linha


def test_mostrar_metricas_grava_no_arquivo(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(legenda, "pasta_legenda", lambda: tmp_path)
    mostrar_metricas(1.0, 2.0)
    linha = (tmp_path / "legenda-atual.txt").read_text(encoding="utf-8")
    assert "MÉTRICA" in linha
    assert "Ouvir: 0.0 s | IA: 1.0 s | Voz: 2.0 s | Total: 0.0 s" in linha
