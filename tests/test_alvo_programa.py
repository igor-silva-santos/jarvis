"""Limpeza do nome falado e busca do programa, sem abrir nada."""

from voice.alvo_programa import limpar_alvo, resolver


def test_limpa_pra_mim_e_programa_da_epic() -> None:
    assert limpar_alvo("pra mim o programa da epic games") == "epic games"
    assert limpar_alvo("o epic") == "epic games"
    assert limpar_alvo("a epic games") == "epic games"
    assert limpar_alvo("o app do discord") == "discord"


def test_resolver_usa_caminho_conhecido(monkeypatch, tmp_path) -> None:
    exe = tmp_path / "EpicGamesLauncher.exe"
    exe.write_bytes(b"x")
    monkeypatch.setattr(
        "voice.alvo_programa._CAMINHOS",
        {"epic games": (str(exe),)},
    )
    assert resolver("epic games") == str(exe)


def test_resolver_desconhecido_sem_atalho(monkeypatch) -> None:
    monkeypatch.setattr("voice.alvo_programa.shutil.which", lambda _nome: None)
    monkeypatch.setattr("voice.alvo_programa._atalho_no_menu", lambda _nome: None)
    monkeypatch.setattr("voice.alvo_programa.buscar_programa.achar_atalho", lambda _nome: None)
    monkeypatch.setattr("voice.alvo_programa.buscar_programa.achar_exe_comum", lambda _nome: None)
    assert resolver("programa inventado xyz") is None
