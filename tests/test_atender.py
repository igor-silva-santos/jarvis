"""Atendimento depois do porteiro, sem microfone."""

import numpy as np

from voice import atender
from voice.porteiro import FRASE_PRONTO, FRASE_PRONTO_ULTRON, Porteiro


def _silenciar_legenda(monkeypatch) -> None:
    monkeypatch.setattr("voice.escutar.legenda", lambda *_a, **_k: None)


def test_fala_sem_nome_nao_vai_ao_cerebro(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr(atender, "_refinar", lambda texto: texto)
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "Ah, caralho!")
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda *_a, **_k: visto.append("chamou") or ("ok", ""),
    )
    historico = [{"role": "user", "content": "oi"}]
    saida = atender.atender_captura(np.zeros(8, dtype=np.float32), historico, Porteiro())
    assert saida is historico
    assert visto == []


def test_que_oracao_sem_nome_nao_encaminha(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "que oração")
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda *_a, **_k: visto.append("chamou") or ("ok", ""),
    )
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert visto == []


def test_que_hora_sao_sem_nome_nao_encaminha(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "que hora são")
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda *_a, **_k: visto.append("chamou") or ("ok", ""),
    )
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert visto == []


def test_jarvis_com_pedido_tira_o_nome_e_encaminha(monkeypatch) -> None:
    visto: list[tuple[str, str]] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "Jarvis, abre o chrome")
    monkeypatch.setattr(atender, "_refinar", lambda texto: texto)
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr("voice.som_pensando.iniciar", lambda: None)
    monkeypatch.setattr("voice.som_pensando.parar", lambda: None)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda cerebro, pedido, _hist, **_k: visto.append((cerebro, pedido))
        or ("Abrindo.", ""),
    )
    monkeypatch.setattr(atender, "_falar_e_medir", lambda *_a, **_k: None)
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert visto == [("jarvis", "abre o chrome")]


def test_resposta_do_ultron_chama_a_fala(monkeypatch) -> None:
    falado: list[tuple[str, str]] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "Ultron, que horas são")
    monkeypatch.setattr(atender, "_refinar", lambda texto: texto)
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr("voice.som_pensando.iniciar", lambda: None)
    monkeypatch.setattr("voice.som_pensando.parar", lambda: None)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda *_a, **_k: ("**Quarta-feira**, às **15:30**.", ""),
    )
    monkeypatch.setattr(
        "voice.escutar.falar.falar",
        lambda texto, **kwargs: falado.append((texto, str(kwargs.get("quem", "")))),
    )
    monkeypatch.setattr("voice.escutar.mostrar_metricas", lambda *_a, **_k: None)
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert falado
    texto, quem = falado[0]
    assert "Quarta-feira" in texto
    assert "**" not in texto
    assert quem == "ultron"


def test_ultron_pesquisa_alok_abre_youtube_com_o_texto(monkeypatch) -> None:
    visto: list[str] = []
    falado: list[str] = []
    cerebro_chamado: list[str] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr(
        "voice.ouvir.transcrever",
        lambda _audio: (
            "Morreu? Ultron, pesquise a música do Alok para mim, no YouTube Music."
        ),
    )
    monkeypatch.setattr(atender, "_refinar", lambda texto: texto)
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr(
        "voice.youtube_music.webbrowser.open",
        lambda url, new=0: visto.append(url) or True,
    )
    monkeypatch.setattr("voice.youtube_music.os.startfile", lambda _url: None, raising=False)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda *_a, **_k: cerebro_chamado.append("chamou") or ("nao", ""),
    )
    monkeypatch.setattr(
        atender,
        "_falar_e_medir",
        lambda _quem, texto, **_k: falado.append(texto),
    )
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert visto
    assert "Alok" in visto[0]
    assert "music.youtube.com/search" in visto[0]
    assert cerebro_chamado == []
    assert falado
    assert "Abri" in falado[0]
    assert "Vou buscar" not in falado[0]


def test_youtube_falhou_nao_diz_que_abriu(monkeypatch) -> None:
    falado: list[str] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr(
        "voice.ouvir.transcrever",
        lambda _audio: "Jarvis, pesquise a música do Alok para mim no YouTube Music.",
    )
    monkeypatch.setattr(atender, "_refinar", lambda texto: texto)
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr("voice.youtube_music.webbrowser.open", lambda *_a, **_k: False)
    monkeypatch.setattr(
        "voice.youtube_music.os.startfile",
        lambda _url: (_ for _ in ()).throw(OSError("falhou")),
        raising=False,
    )
    monkeypatch.setattr(
        atender,
        "_falar_e_medir",
        lambda _quem, texto, **_k: falado.append(texto),
    )
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert falado
    assert "Não consegui abrir" in falado[0]
    assert "Abri" not in falado[0]


def test_ultron_pesquisa_alok_encaminha_texto_completo(monkeypatch) -> None:
    visto: list[tuple[str, str]] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr(
        "voice.ouvir.transcrever",
        lambda _audio: (
            "Morreu? Ultron, pesquise a música do Alok para mim, no YouTube Music."
        ),
    )
    monkeypatch.setattr(atender, "_refinar", lambda texto: texto)
    monkeypatch.setattr("voice.youtube_music.tratar", lambda _texto: None)
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr("voice.som_pensando.iniciar", lambda: None)
    monkeypatch.setattr("voice.som_pensando.parar", lambda: None)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda cerebro, pedido, _hist, **_k: visto.append((cerebro, pedido))
        or ("Certo.", ""),
    )
    monkeypatch.setattr(atender, "_falar_e_medir", lambda *_a, **_k: None)
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert visto
    cerebro, pedido = visto[0]
    assert cerebro == "ultron"
    assert "música do Alok" in pedido
    assert "YouTube Music" in pedido


def test_ultron_com_pedido_vai_ao_openultron(monkeypatch) -> None:
    visto: list[tuple[str, str]] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "Ultron, o clima")
    monkeypatch.setattr(atender, "_refinar", lambda texto: texto)
    _silenciar_legenda(monkeypatch)
    monkeypatch.setattr("voice.som_pensando.iniciar", lambda: None)
    monkeypatch.setattr("voice.som_pensando.parar", lambda: None)
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda cerebro, pedido, _hist, **_k: visto.append((cerebro, pedido))
        or ("Céu limpo.", ""),
    )
    monkeypatch.setattr(atender, "_falar_e_medir", lambda *_a, **_k: None)
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], Porteiro())
    assert visto == [("ultron", "o clima")]


def test_so_o_nome_cumprimenta_e_nao_chama_o_cerebro(monkeypatch) -> None:
    falado: list[str] = []
    visto: list[str] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "Jarvis")
    monkeypatch.setattr("voice.escutar.legenda", lambda *_a: None)
    monkeypatch.setattr(
        "voice.escutar.falar.falar",
        lambda texto, **_k: falado.append(texto),
    )
    monkeypatch.setattr(
        "voice.cerebros.perguntar",
        lambda *_a, **_k: visto.append("chamou") or ("ok", ""),
    )
    porteiro = Porteiro()
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], porteiro)
    assert falado == [FRASE_PRONTO]
    assert visto == []
    assert porteiro.ativo()


def test_so_ultron_cumprimenta_como_ultron(monkeypatch) -> None:
    falado: list[str] = []
    monkeypatch.setattr("voice.ouvir.diagnosticar", lambda _audio: None)
    monkeypatch.setattr("voice.ouvir.transcrever", lambda _audio: "Ultron")
    monkeypatch.setattr("voice.escutar.legenda", lambda *_a: None)
    monkeypatch.setattr(
        "voice.escutar.falar.falar",
        lambda texto, **_k: falado.append(texto),
    )
    porteiro = Porteiro()
    atender.atender_captura(np.zeros(8, dtype=np.float32), [], porteiro)
    assert falado == [FRASE_PRONTO_ULTRON]
    assert porteiro.cerebro_ativo() == "ultron"
