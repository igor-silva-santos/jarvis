"""Casa: o agente trata o pedido; a confirmação crítica continua no loop."""

from voice import casa_fala, escutar


def setup_function() -> None:
    casa_fala.limpar_pendente()


def test_comando_de_casa_vai_ao_agente(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *a, **k: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda pergunta, historico: (
            visto.append(pergunta) or ("Luz da sala ligada.", "", "agente", False)
        ),
    )
    historico = escutar.processar_fala(
        "liga a luz da sala",
        [],
        tempo_ouvir=0.1,
        inicio_total=0.0,
    )
    assert visto == ["liga a luz da sala"]
    assert historico[-1]["content"] == "Luz da sala ligada."


def test_confirmacao_pendente_nao_chama_o_modelo(monkeypatch) -> None:
    falado: list[str] = []
    monkeypatch.setattr(escutar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(
        escutar,
        "_falar_com_metricas",
        lambda texto, **kwargs: falado.append(texto),
    )
    monkeypatch.setattr(escutar.casa_fala, "fala_para_loop", lambda texto: "Porta aberta.")
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda pergunta, historico: (_ for _ in ()).throw(AssertionError("Ollama")),
    )
    casa_fala.tratar("abre a porta")
    assert casa_fala.tem_pendente()
    escutar.processar_fala("confirmo", [], tempo_ouvir=0.1, inicio_total=0.0)
    assert falado == ["Porta aberta."]


def test_para_limpa_confirmacao_pendente(monkeypatch) -> None:
    monkeypatch.setattr(escutar.falar, "interromper", lambda: None)
    casa_fala.tratar("abre a porta")
    assert casa_fala.tem_pendente()
    escutar.processar_fala("para", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert not casa_fala.tem_pendente()
