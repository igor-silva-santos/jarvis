"""Atalhos locais de PC não interceptam mais a fala."""

from voice import comandos_locais


def test_musica_nao_e_mais_comando_local() -> None:
    assert comandos_locais.tratar("Jarvis, próxima música") is None
    assert comandos_locais.tratar("pausa a música") is None


def test_abrir_chrome_vai_para_o_agente() -> None:
    assert comandos_locais.tratar("abre o chrome") is None


def test_pergunta_livre_nao_e_comando_local() -> None:
    assert comandos_locais.tratar("explique buracos negros") is None


def test_programas_abertos_nao_sao_atalho_local() -> None:
    assert comandos_locais.tratar("Quantos programas estão abertos agora") is None
