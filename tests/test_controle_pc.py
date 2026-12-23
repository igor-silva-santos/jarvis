from voice import controle_pc


def test_reconhece_abrir_e_pesquisar() -> None:
    assert controle_pc.e_da_pc("abre o chrome")
    assert controle_pc.e_da_pc("pesquise receita de bolo")
    assert not controle_pc.e_da_pc("que horas são")


def test_abre_epic_com_portugues_falado(monkeypatch) -> None:
    abertos: list[str] = []
    monkeypatch.setattr(controle_pc, "resolver", lambda alvo: f"C:/{alvo}.exe")
    monkeypatch.setattr(controle_pc.os.path, "isfile", lambda _caminho: False)
    monkeypatch.setattr(
        controle_pc.subprocess, "Popen", lambda args, close_fds=True: abertos.append(args[0])
    )
    assert (
        controle_pc.tratar("Abre pra mim o programa da Epic Games.")
        == "Abrindo epic games, senhor."
    )
    assert abertos == ["C:/epic games.exe"]


def test_abrir_chrome_usa_o_executavel(monkeypatch) -> None:
    abertos: list[str] = []
    monkeypatch.setattr(controle_pc, "resolver", lambda alvo: f"C:/{alvo}.exe")
    monkeypatch.setattr(controle_pc.os.path, "isfile", lambda _caminho: False)
    monkeypatch.setattr(
        controle_pc.subprocess, "Popen", lambda args, close_fds=True: abertos.append(args[0])
    )
    assert controle_pc.tratar("abre o chrome") == "Abrindo chrome, senhor."
    assert abertos == ["C:/chrome.exe"]


def test_texto_de_permissao_esta_em_utf8(monkeypatch) -> None:
    monkeypatch.setattr(controle_pc, "resolver", lambda _alvo: None)
    texto = controle_pc.tratar("abre o programa inventado xyz")
    assert texto is not None
    assert "não" in texto.lower()
    assert "Ã" not in texto


def test_ferramenta_midia_envia_tecla_de_proxima_faixa(monkeypatch) -> None:
    chamadas = []
    user32 = type("User32", (), {"keybd_event": lambda self, *args: chamadas.append(args)})()
    monkeypatch.setattr(controle_pc.os, "name", "nt")
    monkeypatch.setattr(
        controle_pc.ctypes, "windll", type("Dlls", (), {"user32": user32})(), raising=False
    )

    assert controle_pc.controlar_midia("next") == "Avançando para a próxima música, senhor."
    assert chamadas == [(0xB0, 0, 0, 0), (0xB0, 0, 0x0002, 0)]
