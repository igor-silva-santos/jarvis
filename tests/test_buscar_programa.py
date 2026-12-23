"""Busca genérica de atalhos, sem abrir programas."""

from pathlib import Path

from voice import buscar_programa
from voice.alvo_programa import listar_parecidos, resolver


def test_acha_atalho_pelo_nome_falado(monkeypatch, tmp_path: Path) -> None:
    pasta = tmp_path / "Programs"
    pasta.mkdir()
    atalho = pasta / "Epic Games Launcher.lnk"
    atalho.write_bytes(b"x")
    monkeypatch.setattr(buscar_programa, "pastas_atalhos", lambda: [pasta])
    assert buscar_programa.achar_atalho("epic games") == str(atalho)


def test_candidatos_lista_nomes_parecidos(monkeypatch, tmp_path: Path) -> None:
    pasta = tmp_path / "Programs"
    pasta.mkdir()
    (pasta / "Epic Games Launcher.lnk").write_bytes(b"x")
    (pasta / "Steam.lnk").write_bytes(b"x")
    monkeypatch.setattr(buscar_programa, "pastas_atalhos", lambda: [pasta])
    nomes = buscar_programa.candidatos("epic")
    assert any("Epic" in nome for nome in nomes)


def test_resolver_cai_no_atalho_se_o_exe_conhecido_faltar(monkeypatch, tmp_path: Path) -> None:
    atalho = tmp_path / "Epic Games Launcher.lnk"
    atalho.write_bytes(b"x")
    monkeypatch.setattr("voice.alvo_programa._CAMINHOS", {"epic games": ()})
    monkeypatch.setattr("voice.alvo_programa.shutil.which", lambda _nome: None)
    monkeypatch.setattr(
        "voice.alvo_programa.buscar_programa.achar_atalho",
        lambda nome: str(atalho) if "epic" in nome else None,
    )
    monkeypatch.setattr("voice.alvo_programa.buscar_programa.achar_exe_comum", lambda _n: None)
    assert resolver("pra mim o programa da epic games") == str(atalho)


def test_listar_parecidos_limpa_o_portugues(monkeypatch) -> None:
    monkeypatch.setattr(
        "voice.alvo_programa.buscar_programa.candidatos",
        lambda nome, limite=8: [nome],
    )
    assert listar_parecidos("o programa da epic games") == ["epic games"]
