"""Frases curtas de espera — tom do JARVIS (Marvel), sem passar pelo LLM."""

from __future__ import annotations

import random

_AVISO_OLLAMA = (
    "Um momento, senhor.",
    "Verificando, senhor.",
    "Permita-me consultar isso, senhor.",
    "Deixe-me ver, senhor.",
    "Estou analisando, senhor.",
    "Só um instante, senhor.",
    "Como desejar, senhor. Um momento.",
)

_AVISO_OLLAMA_LENTO = (
    "Ainda estou processando, senhor.",
    "Quase lá, senhor.",
    "Continuo analisando, senhor.",
)

_BRIEFING_PREPARO = (
    "Um instante, senhor. Estou reunindo as informações do dia.",
    "Permita-me preparar o seu briefing, senhor.",
)


def aviso_antes_ollama() -> str:
    return random.choice(_AVISO_OLLAMA)


def aviso_ollama_demorado() -> str:
    return random.choice(_AVISO_OLLAMA_LENTO)


def aviso_preparar_briefing() -> str:
    return random.choice(_BRIEFING_PREPARO)
