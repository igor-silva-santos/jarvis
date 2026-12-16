"""Testes do teto de 350 linhas por arquivo Python."""

from pathlib import Path

from scripts import checar_linhas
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


def test_contar_linhas_de_arquivo_vazio(tmp_path: Path) -> None:
    arquivo = tmp_path / "vazio.py"
    arquivo.write_text("", encoding="utf-8")
    assert checar_linhas.contar_linhas(arquivo) == 0


def test_main_sem_violacoes(monkeypatch, capsys) -> None:
    monkeypatch.setattr(checar_linhas, "acima_do_limite", lambda raiz: [])
    assert checar_linhas.main() == 0
    assert "OK:" in capsys.readouterr().out


def test_main_com_violacoes(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(checar_linhas, "raiz_do_repositorio", lambda: tmp_path)
    arquivo = tmp_path / "longo.py"
    monkeypatch.setattr(checar_linhas, "acima_do_limite", lambda raiz: [(arquivo, LIMITE + 1)])
    assert checar_linhas.main() == 1
    saida = capsys.readouterr().out
    assert "FALHA: 1 arquivo(s)" in saida
    assert "longo.py: 351 linhas" in saida


def test_venv_e_ignorado(tmp_path: Path) -> None:
    pasta = tmp_path / ".venv"
    pasta.mkdir()
    arquivo = pasta / "longo.py"
    arquivo.write_text("x = 1\n" * (LIMITE + 1), encoding="utf-8")
    assert acima_do_limite(tmp_path) == []
