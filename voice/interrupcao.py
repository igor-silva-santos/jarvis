"""Interrompe a fala do JARVIS só por tecla. O microfone não corta o alto-falante."""

from __future__ import annotations

import sys


def tecla_interrupcao() -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import msvcrt
    except ImportError:
        return None
    if not msvcrt.kbhit():
        return None
    tecla = msvcrt.getwch()
    if tecla == "\x1b":
        return "parar"
    if tecla in {"\r", "\n", " "}:
        return "ouvir"
    return None


def motivo_interrupcao(*, inicio: float = 0.0, agora: float | None = None) -> str | None:
    del inicio, agora
    return tecla_interrupcao()


def descartar_teclas() -> None:
    """Esvazia o buffer do teclado para um Enter antigo não cortar a fala."""
    if sys.platform != "win32":
        return
    try:
        import msvcrt
    except ImportError:
        return
    while msvcrt.kbhit():
        msvcrt.getwch()
