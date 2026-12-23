"""Busca estreita no YouTube Music, sem abrir o navegador de verdade."""

from voice import youtube_music


def test_pedido_explicito_de_musica_no_youtube() -> None:
    assert youtube_music.pedido_explicito(
        "pesquise a música do Alok para mim, no YouTube Music"
    )
    assert youtube_music.pedido_explicito(
        "Morreu? pesquise a música do Alok para mim, no YouTube Music"
    )
    assert not youtube_music.pedido_explicito("que horas são")
    assert not youtube_music.pedido_explicito(
        "você abriu o YouTube Music, eu só falo que abriu"
    )


def test_consulta_pega_o_artista() -> None:
    assert (
        youtube_music.consulta("pesquise a música do Alok para mim, no YouTube Music")
        == "Alok"
    )
    assert "Alok" in youtube_music.consulta(
        "Morreu? pesquise a música do Alok para mim, no YouTube Music"
    )


def test_abre_busca_no_navegador(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr(
        youtube_music.webbrowser,
        "open",
        lambda url, new=0: visto.append(url) or True,
    )
    monkeypatch.setattr(youtube_music.os, "startfile", lambda _url: None, raising=False)
    fala = youtube_music.tratar(
        "pesquise a música do Alok para mim, no YouTube Music"
    )
    assert visto
    assert "music.youtube.com/search" in visto[0]
    assert "Alok" in visto[0]
    assert fala is not None
    assert "Abri" in fala
    assert "Alok" in fala


def test_falha_do_navegador_nao_afirma_abertura(monkeypatch) -> None:
    monkeypatch.setattr(youtube_music.webbrowser, "open", lambda *_a, **_k: False)
    monkeypatch.setattr(
        youtube_music.os,
        "startfile",
        lambda _url: (_ for _ in ()).throw(OSError("falhou")),
        raising=False,
    )
    fala = youtube_music.tratar(
        "pesquise a música do Alok para mim, no YouTube Music"
    )
    assert fala is not None
    assert "Não consegui abrir" in fala
    assert "Abri" not in fala
    assert "Vou buscar" not in fala


def test_reclamacao_nao_abre_youtube(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr(
        youtube_music.webbrowser,
        "open",
        lambda url, new=0: visto.append(url) or True,
    )
    assert (
        youtube_music.tratar("você abriu o YouTube Music, eu só falo que abriu")
        is None
    )
    assert visto == []
