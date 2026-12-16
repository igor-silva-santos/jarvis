"""Persona JARVIS em português."""

from pathlib import Path

from voice import conversa, persona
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


def test_sem_arquivo_usa_o_fallback(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(persona, "ARQUIVO", tmp_path / "nao-existe.md")
    texto = persona.texto_modo_voz()
    assert "assistente pessoal do Igor" in texto


def test_secao_inexistente_devolve_none() -> None:
    assert persona._secao("# Título\n\nSem seção.", "Modo voz") is None


def test_caminho_da_persona() -> None:
    assert persona.caminho_persona().name == "jarvis-pt.md"
