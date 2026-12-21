"""Classificação de frases da casa, sem rede."""

from voice.intencao_casa import classificar, pede_confirmacao, pede_recusa


def test_ligar_luz_e_acao() -> None:
    assert classificar("liga a luz da sala") == "acao"
    assert classificar("apague a lâmpada") == "acao"


def test_abrir_porta_e_critica() -> None:
    assert classificar("abre a porta da frente") == "critica"
    assert classificar("destranca a fechadura") == "critica"


def test_temperatura_e_consulta() -> None:
    assert classificar("qual a temperatura do quarto") == "consulta"
    assert classificar("a luz da sala está ligada") == "consulta"


def test_conversa_comum_nao_e_casa() -> None:
    assert classificar("bom dia") == "nenhuma"
    assert classificar("que horas são") == "nenhuma"
    assert classificar("me conta uma curiosidade") == "nenhuma"
    assert classificar("abre a conversa") == "nenhuma"


def test_confirmacao_e_recusa() -> None:
    assert pede_confirmacao("confirmo")
    assert pede_confirmacao("sim")
    assert not pede_confirmacao("talvez")
    assert pede_recusa("não")
    assert pede_recusa("cancelar")
    assert not pede_recusa("confirmo")
