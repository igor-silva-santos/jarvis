"""Contagem local de programas abertos, com janelas falsas."""

from voice import ferramentas, programas_abertos


def test_reconhece_a_pergunta_do_log() -> None:
    assert programas_abertos.pergunta_programas_abertos(
        "quantos programas estao abertos agora na minha maquina"
    )
    assert programas_abertos.pergunta_programas_abertos("quais apps estão abertos")
    assert not programas_abertos.pergunta_programas_abertos("que horas são")


def test_frase_conta_e_cita_alguns(monkeypatch) -> None:
    monkeypatch.setattr(programas_abertos.os, "name", "nt")
    monkeypatch.setattr(
        programas_abertos,
        "listar_janelas",
        lambda: ["Chrome", "Discord", "Cursor", "Spotify", "Epic Games"],
    )
    frase = programas_abertos.frase_programas_abertos()
    assert "5 programas abertos" in frase
    assert "Chrome" in frase
    assert "e outros" in frase


def test_ferramenta_lista_programas_para_o_agente(monkeypatch) -> None:
    monkeypatch.setattr(
        programas_abertos,
        "frase_programas_abertos",
        lambda: "Há 3 programas abertos, senhor. Alguns: Chrome, Discord, Cursor.",
    )
    texto = ferramentas.executar("list_open_programs", {})
    assert "3 programas" in texto
