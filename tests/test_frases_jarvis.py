"""Frases de espera no estilo JARVIS."""

from voice import frases_jarvis


def test_aviso_ollama_tem_senhor() -> None:
    frase = frases_jarvis.aviso_antes_ollama()
    assert "senhor" in frase.lower()


def test_aviso_demorado_tem_senhor() -> None:
    frase = frases_jarvis.aviso_ollama_demorado()
    assert "senhor" in frase.lower()


def test_briefing_preparo_tem_senhor() -> None:
    frase = frases_jarvis.aviso_preparar_briefing()
    assert "senhor" in frase.lower()
