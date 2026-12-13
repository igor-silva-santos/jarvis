"""Testes do teto de 350 linhas por arquivo Python."""

from pathlib import Path

from scripts.checar_linhas import LIMITE, acima_do_limite


def test_arquivo_dentro_do_limite_passa(tmp_path: Path) -> None:
    arquivo = tmp_path / "curto.py"
    arquivo.write_text("x = 1\n", encoding="utf-8")
    assert acima_do_limite(tmp_path) == []


def test_arquivo_acima_do_limite_falha(tmp_path: Path) -> None:
    arquivo = tmp_path / "longo.py"
    arquivo.write_text("x = 1\n" * (LIMITE + 1), encoding="utf-8")
    violacoes = acima_do_limite(tmp_path)
    assert violacoes == [(arquivo, LIMITE + 1)]


def test_powershell_tambem_conta(tmp_path: Path) -> None:
    arquivo = tmp_path / "longo.ps1"
    arquivo.write_text("# x\n" * (LIMITE + 1), encoding="utf-8")
    assert acima_do_limite(tmp_path) == [(arquivo, LIMITE + 1)]


def test_outros_sufixos_sao_ignorados(tmp_path: Path) -> None:
    arquivo = tmp_path / "notas.txt"
    arquivo.write_text("x\n" * (LIMITE + 1), encoding="utf-8")
    assert acima_do_limite(tmp_path) == []


def test_venv_e_ignorado(tmp_path: Path) -> None:
    pasta = tmp_path / ".venv"
    pasta.mkdir()
    arquivo = pasta / "longo.py"
    arquivo.write_text("x = 1\n" * (LIMITE + 1), encoding="utf-8")
    assert acima_do_limite(tmp_path) == []
