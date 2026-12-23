"""Testes do cache e da geração do briefing falado."""

import subprocess
import types
from pathlib import Path

from voice import briefing_fala, escutar


def test_gerar_briefing_registra_erro_sem_conteudo(tmp_path: Path, monkeypatch) -> None:
    log_dir = tmp_path / "logs"
    monkeypatch.setattr(briefing_fala, "pasta_log", lambda: log_dir)
    monkeypatch.setattr(briefing_fala, "gerar_briefing", lambda: (None, "token expirado"))
    falado: list[str] = []

    def registrar_fala(texto, **kwargs):
        falado.append(texto)

    monkeypatch.setattr(escutar.falar, "falar", registrar_fala)
    monkeypatch.setattr(briefing_fala, "ler_briefing_cache", lambda: None)
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda _f: None)
    escutar.tratar_bom_dia()
    assert falado[-1] == "Não consegui gerar o briefing agora."
    log = (log_dir / "escutar.log").read_text(encoding="utf-8")
    assert "token expirado" in log
    assert "Briefing" not in log


def test_pasta_log_no_linux(monkeypatch) -> None:
    monkeypatch.setattr(briefing_fala.sys, "platform", "linux")
    assert briefing_fala.pasta_log().parts[-4:] == (".local", "share", "jarvis-casa", "logs")


def test_ler_briefing_sem_arquivo(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(briefing_fala, "arquivo_briefing_hoje", lambda: tmp_path / "nao-existe.txt")
    assert briefing_fala.ler_briefing_cache() is None


def test_tratar_bom_dia_gera_e_salva(monkeypatch) -> None:
    falado: list[str] = []
    salvo: list[str] = []
    monkeypatch.setattr(briefing_fala, "ler_briefing_cache", lambda: None)
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda frase: None)
    monkeypatch.setattr(briefing_fala, "gerar_briefing", lambda: ("Texto novo.", None))
    monkeypatch.setattr(briefing_fala, "salvar_briefing_cache", lambda texto: salvo.append(texto))
    monkeypatch.setattr(escutar.falar, "falar", lambda texto, **kwargs: falado.append(texto))
    escutar.tratar_bom_dia()
    assert salvo == ["Texto novo."]
    assert falado == ["Texto novo."]


def test_pastas_por_plataforma(monkeypatch) -> None:
    monkeypatch.setattr(briefing_fala.sys, "platform", "win32")
    assert briefing_fala.pasta_cache().parts[-4:] == ("AppData", "Local", "jarvis-casa", "cache")
    assert briefing_fala.pasta_log().parts[-4:] == ("AppData", "Local", "jarvis-casa", "logs")
    monkeypatch.setattr(briefing_fala.sys, "platform", "linux")
    assert briefing_fala.pasta_cache().parts[-4:] == (".local", "share", "jarvis-casa", "cache")


def test_salvar_e_ler_briefing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(briefing_fala, "pasta_cache", lambda: tmp_path)
    briefing_fala.salvar_briefing_cache("  Briefing do dia.  ")
    assert briefing_fala.ler_briefing_cache() == "Briefing do dia."
    briefing_fala.arquivo_briefing_hoje().write_text("   ", encoding="utf-8")
    assert briefing_fala.ler_briefing_cache() is None


def test_gerar_briefing_sem_script(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(briefing_fala, "SCRIPT_JARVIS", tmp_path / "nao-existe.ps1")
    assert briefing_fala.gerar_briefing() == (None, "jarvis.ps1 não encontrado")


def test_gerar_briefing_sucesso(monkeypatch) -> None:
    monkeypatch.setattr(
        briefing_fala.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=" Briefing pronto. ", stderr=""),
    )
    assert briefing_fala.gerar_briefing() == ("Briefing pronto.", None)


def test_gerar_briefing_timeout(monkeypatch) -> None:
    def estoura(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="powershell", timeout=1)

    monkeypatch.setattr(briefing_fala.subprocess, "run", estoura)
    assert briefing_fala.gerar_briefing() == (None, "timeout ao gerar briefing")


def test_gerar_briefing_com_erro_do_comando(monkeypatch) -> None:
    monkeypatch.setattr(
        briefing_fala.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=1, stdout="", stderr="token expirado"),
    )
    assert briefing_fala.gerar_briefing() == (None, "token expirado")


def test_gerar_briefing_vazio(monkeypatch) -> None:
    monkeypatch.setattr(
        briefing_fala.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="   ", stderr=""),
    )
    assert briefing_fala.gerar_briefing() == (None, "briefing vazio")
