"""Persona JARVIS em português."""

from voice import conversa
from voice.persona import instrucao_sistema, texto_modo_voz


def test_modo_voz_cita_jarvis_e_senhor() -> None:
    texto = texto_modo_voz()
    assert "JARVIS" in texto
    assert "senhor" in texto.lower()


def test_instrucao_inclui_relogio() -> None:
    bloco = instrucao_sistema("15:30 do dia 22/10/2026")
    assert "15:30" in bloco
    assert "única fonte" in bloco.lower() or "Relógio" in bloco


def test_mensagens_usam_persona_no_sistema() -> None:
    pacote = conversa.mensagens([], "Olá")
    sistema = pacote[0]["content"]
    assert "senhor" in sistema.lower()
    assert "JARVIS" in sistema
