"""Confirmação de ação crítica e recusa, sem Home Assistant de verdade."""

from voice import casa_fala


def setup_function() -> None:
    casa_fala.limpar_pendente()


def test_frase_comum_nao_e_da_casa() -> None:
    assert casa_fala.tratar("que horas são") is None
    assert not casa_fala.tem_pendente()


def test_acao_simples_chama_a_casa(monkeypatch) -> None:
    monkeypatch.setattr(casa_fala.casa, "processar", lambda texto: ("Luz ligada.", ""))
    assert casa_fala.tratar("liga a luz da sala") == "Luz ligada."


def test_critica_pede_confirmacao_e_so_depois_age(monkeypatch) -> None:
    chamadas: list[str] = []

    def processar(texto: str):
        chamadas.append(texto)
        return "Porta aberta.", ""

    monkeypatch.setattr(casa_fala.casa, "processar", processar)
    pedido = casa_fala.tratar("abre a porta")
    assert "confirmo" in pedido.lower()
    assert chamadas == []
    assert casa_fala.tem_pendente()
    assert casa_fala.tratar("talvez") == casa_fala._AINDA_PENDENTE
    assert chamadas == []
    assert casa_fala.tratar("confirmo") == "Porta aberta."
    assert chamadas == ["abre a porta"]
    assert not casa_fala.tem_pendente()


def test_recusa_nao_chama_a_casa(monkeypatch) -> None:
    monkeypatch.setattr(
        casa_fala.casa,
        "processar",
        lambda texto: (_ for _ in ()).throw(AssertionError("não deveria chamar")),
    )
    casa_fala.tratar("abre a garagem")
    assert casa_fala.tratar("não") == casa_fala._CANCELOU
    assert not casa_fala.tem_pendente()


def test_diagnostico_quando_a_casa_falha(monkeypatch) -> None:
    monkeypatch.setattr(
        casa_fala.casa,
        "processar",
        lambda texto: (None, "O Home Assistant não está respondendo, senhor."),
    )
    assert "não está respondendo" in casa_fala.fala_para_loop("liga a luz")
