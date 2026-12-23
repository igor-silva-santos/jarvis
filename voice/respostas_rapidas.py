"""Hora e data de emergência, só se o modelo estiver fora do ar."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime

_MESES = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


def _agora_local() -> datetime:
    return datetime.now().astimezone()


def _normalizar(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acento)).strip()


def pergunta_sobre_data(texto: str) -> bool:
    norm = _normalizar(texto)
    return bool(
        re.search(
            r"\b(que dia|qual dia|que data|qual data|data de hoje|dia de hoje|como e a data)\b",
            norm,
        )
    )


def pergunta_sobre_hora(texto: str) -> bool:
    norm = _normalizar(texto)
    return bool(re.search(r"\b(hora|horas|horario|relogio)\b", norm))


def resposta_sobre_hora(texto: str) -> bool:
    norm = _normalizar(texto)
    return bool(
        re.search(r"\b(relogio|horario|hora atual)\b", norm)
        or re.match(r"^(sao|agora sao)\s+", norm)
    )


def pergunta_pesquisa_web(texto: str) -> bool:
    norm = _normalizar(texto)
    return bool(
        re.search(
            r"\b(pesquisa|pesquise|pesquisar|busca|buscar|google|internet|na web|na rede)\b",
            norm,
        )
    )


def frase_sem_internet() -> str:
    return (
        "Senhor, ainda não tenho acesso à internet para pesquisar. "
        "Posso usar o relógio, a data, o briefing ou conversar com o modelo local."
    )


def _por_extenso(valor: int) -> str:
    try:
        from num2words import num2words

        return num2words(valor, lang="pt_BR")
    except Exception:
        return str(valor)


def frase_data() -> str:
    agora = _agora_local()
    dia = _por_extenso(agora.day)
    mes = _MESES[agora.month - 1]
    ano = _por_extenso(agora.year)
    return f"Hoje é dia {dia} de {mes} de {ano}, senhor."


def frase_hora() -> str:
    agora = _agora_local()
    hora = _por_extenso(agora.hour)
    if agora.minute == 0:
        return f"São {hora} horas em ponto, senhor."
    minuto = _por_extenso(agora.minute)
    return f"São {hora} e {minuto}, senhor."


def emergencia_relogio(texto: str) -> str | None:
    """Hora ou data locais quando o cérebro não respondeu."""
    if pergunta_sobre_data(texto):
        return frase_data()
    if pergunta_sobre_hora(texto):
        return frase_hora()
    return None


def resposta_direta(texto: str) -> str | None:
    """Não intercepta conversa. Relógio local só via emergencia_relogio."""
    del texto
    return None
