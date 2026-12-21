"""Reconhece pedido de casa em português, sem chamar o Home Assistant."""

from __future__ import annotations

import re

_ACENTOS = str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc")

_VERBOS = frozenset(
    {
        "liga",
        "ligar",
        "ligue",
        "desliga",
        "desligar",
        "desligue",
        "acende",
        "acender",
        "acenda",
        "apaga",
        "apagar",
        "apague",
        "abre",
        "abrir",
        "abra",
        "fecha",
        "fechar",
        "feche",
        "tranca",
        "trancar",
        "destranca",
        "destrancar",
    }
)
_APARELHOS = frozenset(
    {
        "luz",
        "luzes",
        "lampada",
        "lampadas",
        "tomada",
        "tomadas",
        "tv",
        "televisao",
        "ar",
        "ventilador",
        "cortina",
        "cortinas",
        "persiana",
        "persianas",
        "porta",
        "portas",
        "portao",
        "portoes",
        "fechadura",
        "alarme",
        "garagem",
        "interruptor",
    }
)
_CRITICOS = frozenset(
    {
        "porta",
        "portas",
        "portao",
        "portoes",
        "fechadura",
        "alarme",
        "garagem",
        "tranca",
    }
)
_CONSULTA = frozenset({"temperatura", "umidade", "ligado", "ligada", "ligados", "ligadas"})


def normalizar(texto: str) -> str:
    limpo = texto.lower().strip().translate(_ACENTOS)
    limpo = re.sub(r"[^\w\s]", " ", limpo, flags=re.UNICODE)
    return re.sub(r"\s+", " ", limpo).strip()


def _palavras(texto: str) -> set[str]:
    return set(normalizar(texto).split())


def classificar(texto: str) -> str:
    """Devolve nenhuma, consulta, acao ou critica."""
    palavras = _palavras(texto)
    if not palavras:
        return "nenhuma"
    tem_aparelho = bool(palavras & _APARELHOS)
    tem_verbo = bool(palavras & _VERBOS)
    if tem_verbo and tem_aparelho:
        if palavras & _CRITICOS:
            return "critica"
        return "acao"
    if tem_aparelho and (palavras & _CONSULTA):
        return "consulta"
    if "temperatura" in palavras or "umidade" in palavras:
        return "consulta"
    return "nenhuma"


def pede_confirmacao(texto: str) -> bool:
    palavras = _palavras(texto)
    return bool(palavras & {"confirmo", "confirma"}) or normalizar(texto) in {
        "pode",
        "sim",
        "pode sim",
        "sim confirmo",
    }


def pede_recusa(texto: str) -> bool:
    palavras = _palavras(texto)
    return bool(palavras & {"nao", "cancela", "cancelar", "negativo"})
