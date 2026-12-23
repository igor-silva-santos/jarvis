"""Relógio local enviado aos cérebros para hora e data não serem inventadas."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime

FUSO = "America/Sao_Paulo"
_DIAS = (
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
)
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
_HORA_INGLES = re.compile(
    r"\b(\d{1,2}:\d{2}\s*(?:AM|PM)|AM|PM|current time|time zone|timezone)\b",
    flags=re.IGNORECASE,
)


def agora() -> datetime:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo(FUSO))
    except Exception:
        return datetime.now().astimezone()


def texto(instante: datetime | None = None) -> str:
    atual = instante or agora()
    dia = _DIAS[atual.weekday()]
    return f"{dia}, {atual.strftime('%d/%m/%Y')}, {atual.strftime('%H:%M')}, fuso {FUSO}"


def contexto_sistema(instante: datetime | None = None, cerebro: str = "jarvis") -> str:
    base = (
        "Relógio local do computador (única fonte para hora e data): "
        f"{texto(instante)}. Não invente outra data nem outro horário. "
        "Responda em português do Brasil, em uma ou duas frases, sem markdown. "
        "Use hora no formato 24 horas, por exemplo 20:44. "
        "Nunca afirme que abriu um site, programa ou pesquisa se isso não aconteceu. "
        "Se o usuário reclamar que uma ação não ocorreu, não finja que ocorreu."
    )
    if cerebro == "ultron":
        return (
            base
            + " Você é o Ultron. Fale somente em português do Brasil, nunca em inglês. "
            "Respostas curtas, para serem faladas em voz alta. "
            "O pedido do usuário está completo na mensagem; use todos os termos da pesquisa."
        )
    return base


def pedido_com_relogio(
    pedido: str,
    instante: datetime | None = None,
    cerebro: str = "jarvis",
) -> str:
    limpo = pedido.strip()
    extra = ""
    if cerebro == "ultron":
        extra = (
            " Responda em português do Brasil, hora em 24 horas, "
            "uma ou duas frases curtas para fala."
        )
    return (
        f"Pedido completo do usuário: {limpo}\n"
        f"(Agora no computador: {texto(instante)}. Use esta data e hora.{extra})"
    )


def _normalizar(texto_bruto: str) -> str:
    sem_acento = "".join(
        letra
        for letra in unicodedata.normalize("NFD", texto_bruto.lower())
        if unicodedata.category(letra) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acento)).strip()


def frase_hora_falada(instante: datetime | None = None) -> str:
    atual = instante or agora()
    dia = _DIAS[atual.weekday()]
    mes = _MESES[atual.month - 1]
    hora = atual.strftime("%H:%M").replace(":", "h")
    return f"São {hora} de {dia}, {atual.day} de {mes} de {atual.year}."


def ajustar_resposta(
    pedido: str,
    resposta: str,
    instante: datetime | None = None,
) -> str:
    """Se o cérebro devolveu hora em inglês, fala o relógio local em português."""
    if not re.search(r"\b(hora|horas|horario|relogio)\b", _normalizar(pedido)):
        return resposta
    if not _HORA_INGLES.search(resposta):
        return resposta
    return frase_hora_falada(instante)
