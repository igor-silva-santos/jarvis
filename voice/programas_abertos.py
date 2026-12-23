"""Conta programas com janela visível, sem alterar nada no computador."""

from __future__ import annotations

import ctypes
import os
import re
import unicodedata
from ctypes import wintypes

_IGNORAR = {
    "program manager",
    "windows input experience",
    "microsoft text input application",
}


def _normalizar(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acento)).strip()


def pergunta_programas_abertos(texto: str) -> bool:
    frase = _normalizar(texto)
    if re.search(r"\b(quantos|quais)\b", frase) and re.search(
        r"\b(programas?|aplicativos?|apps?|janelas?)\b", frase
    ):
        return True
    return bool(
        re.search(
            r"\b(programas?|aplicativos?|apps?|janelas?) (estao |ta )?abert",
            frase,
        )
    )


def listar_janelas() -> list[str]:
    """Títulos das janelas visíveis com nome. Lista vazia fora do Windows."""
    if os.name != "nt":
        return []
    user32 = ctypes.windll.user32
    titulos: list[str] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _cada(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        tamanho = int(user32.GetWindowTextLengthW(hwnd))
        if tamanho <= 0:
            return True
        buf = ctypes.create_unicode_buffer(tamanho + 1)
        user32.GetWindowTextW(hwnd, buf, tamanho + 1)
        nome = buf.value.strip()
        if nome and _normalizar(nome) not in _IGNORAR:
            titulos.append(nome)
        return True

    user32.EnumWindows(_cada, 0)
    vistos: set[str] = set()
    unicos: list[str] = []
    for titulo in titulos:
        chave = _normalizar(titulo)
        if chave in vistos:
            continue
        vistos.add(chave)
        unicos.append(titulo)
    return unicos


def frase_programas_abertos() -> str:
    janelas = listar_janelas()
    if os.name != "nt":
        return "Só consigo contar os programas abertos no Windows, senhor."
    if not janelas:
        return "Não vi programas com janela aberta agora, senhor."
    quantidade = len(janelas)
    amostra = ", ".join(janelas[:4])
    if quantidade == 1:
        return f"Há 1 programa aberto, senhor: {amostra}."
    extra = "" if quantidade <= 4 else " e outros"
    return f"Há {quantidade} programas abertos, senhor. Alguns: {amostra}{extra}."
