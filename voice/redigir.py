"""Risca segredos antes de um texto sair do computador."""

from __future__ import annotations

import os
import re

OCULTO = "[oculto]"

_PADROES = (
    re.compile(r"nvapi-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"sk-or-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
)
_ROTULO = re.compile(r"(?i)\b(senha|password|token|api[_-]?key|secret)\b(\s*[:=]\s*)(\S+)")
_OTP = re.compile(r"(?i)\b(c[oó]digo|otp|pin)\b(\s*[:=]?\s*)(\d{4,8})\b")
_CARTAO = re.compile(r"\b(?:\d[ \-]*?){13,19}\b")
_NOMES_SEGREDO = ("KEY", "TOKEN", "SECRET", "PASSWORD", "SENHA")


def _luhn(digitos: str) -> bool:
    total = 0
    dobrar = False
    for caractere in reversed(digitos):
        numero = int(caractere)
        if dobrar:
            numero *= 2
            if numero > 9:
                numero -= 9
        total += numero
        dobrar = not dobrar
    return total % 10 == 0


def _segredos_do_ambiente() -> list[str]:
    valores: list[str] = []
    for nome, valor in os.environ.items():
        if len(valor) < 8:
            continue
        if any(marca in nome.upper() for marca in _NOMES_SEGREDO):
            valores.append(valor)
    valores.sort(key=len, reverse=True)
    return valores


def _cartao(achado: re.Match[str]) -> str:
    digitos = re.sub(r"\D", "", achado.group(0))
    if 13 <= len(digitos) <= 19 and _luhn(digitos):
        return OCULTO
    return achado.group(0)


def texto(valor: str) -> str:
    if not valor:
        return valor
    limpo = valor
    for segredo in _segredos_do_ambiente():
        limpo = limpo.replace(segredo, OCULTO)
    for padrao in _PADROES:
        limpo = padrao.sub(OCULTO, limpo)
    limpo = _ROTULO.sub(lambda m: f"{m.group(1)}{m.group(2)}{OCULTO}", limpo)
    limpo = _OTP.sub(lambda m: f"{m.group(1)}{m.group(2)}{OCULTO}", limpo)
    return _CARTAO.sub(_cartao, limpo)


def mensagens(itens: list[dict[str, str]]) -> list[dict[str, str]]:
    return [{"role": item["role"], "content": texto(item["content"])} for item in itens]
