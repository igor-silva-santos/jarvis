"""Testes de hora do sistema na conversa."""

from voice.conversa import _pergunta_sobre_data, _pergunta_sobre_hora, mensagens


def test_detecta_pergunta_de_hora() -> None:
    assert _pergunta_sobre_hora("Que horas são?")
    assert not _pergunta_sobre_hora("Que dia hoje?")
    assert not _pergunta_sobre_hora("Qual a capital da França?")


def test_detecta_pergunta_de_data() -> None:
    assert _pergunta_sobre_data("Que dia hoje?")
    assert not _pergunta_sobre_data("Que horas são?")


def test_mensagens_incluem_relogio_na_pergunta_de_hora() -> None:
    corpo = mensagens([], "Que horas são?")
    usuario = corpo[-1]["content"]
    sistema = corpo[0]["content"]
    assert "Relógio do computador" in sistema
    assert "Use exatamente este horário" in usuario
