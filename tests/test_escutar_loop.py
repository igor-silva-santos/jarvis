"""Testes do loop com porteiro, com entrada e voz falsas."""

from voice import escutar


def _preparar(monkeypatch, *, entrada: int | None = 3) -> None:
    from voice import cerebros, dispositivos, loop_voz

    monkeypatch.setattr(dispositivos, "indice_entrada", lambda: entrada)
    monkeypatch.setattr("voice.melhor_microfone.usar_melhor", lambda: entrada)
    monkeypatch.setattr(escutar, "nome_entrada", lambda indice: "Mic")
    monkeypatch.setattr(escutar, "_texto_ajuda_gravacao", lambda: "Ajuda.")
    monkeypatch.setattr(escutar.falar, "aquecer_voz", lambda: None)
    monkeypatch.setattr(escutar.ouvir, "aquecer", lambda: None)
    monkeypatch.setattr(cerebros, "no_ar", lambda _cerebro: False)
    monkeypatch.setattr(cerebros, "aquecer_chat", lambda _cerebro: False)
    monkeypatch.setattr(
        cerebros,
        "url_saude",
        lambda cerebro: (
            "http://127.0.0.1:8001/health"
            if cerebro == "ultron"
            else "http://127.0.0.1:8000/health"
        ),
    )
    monkeypatch.setattr(
        loop_voz, "gravar_uma_vez", lambda **_k: (_ for _ in ()).throw(KeyboardInterrupt)
    )


def test_loop_aguarda_o_nome_jarvis_ou_ultron(monkeypatch, capsys) -> None:
    _preparar(monkeypatch)
    escutar.loop_apertar_para_falar()
    saida = capsys.readouterr().out
    assert "fale Jarvis ou Ultron" in saida
    assert "Aguardando o nome Jarvis ou Ultron" in saida
    assert "Enter para falar" not in saida
    assert "Até logo" in saida


def test_loop_encaminha_audio_e_escuta_de_novo(monkeypatch) -> None:
    from voice import atender, loop_voz

    _preparar(monkeypatch)
    gravacoes = iter(["audio", KeyboardInterrupt])
    processados = []

    def gravar(**_k):
        proximo = next(gravacoes)
        if proximo is KeyboardInterrupt:
            raise KeyboardInterrupt
        return proximo

    monkeypatch.setattr(loop_voz, "gravar_uma_vez", gravar)
    monkeypatch.setattr(
        atender,
        "atender_captura",
        lambda audio, historico, _porteiro: processados.append(audio) or historico,
    )
    escutar.loop_apertar_para_falar()
    assert processados == ["audio"]


def test_main_chama_o_loop(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(escutar, "loop_apertar_para_falar", lambda: chamadas.append(1))
    assert escutar.main() == 0
    assert chamadas == [1]
