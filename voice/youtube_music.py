"""Abre busca de música no YouTube Music quando o pedido é explícito."""

from __future__ import annotations

import os
import re
import unicodedata
import urllib.parse
import webbrowser

_BUSCA = "https://music.youtube.com/search?q="
_INICIO = "https://music.youtube.com/"
_VERBOS = re.compile(
    r"\b(pesquise|pesquisar|pesquisa|busque|buscar|busca|procure|procura|"
    r"toque|tocar|toca|coloque|coloca|abra|abrir|abre|play)\b"
)
_RECLAMA = re.compile(
    r"\b(voce abriu|ja abriu|nao abriu|eu so falo|so falou|so falo que abriu)\b"
)
_MUSICA_DE = re.compile(
    r"m[uú]sica\s+(?:do|da|de)\s+(.+?)(?:\s+para mim|\s+pra mim|\s+no youtube|$)",
    flags=re.IGNORECASE,
)
_LIXO = {
    "pesquise",
    "pesquisar",
    "pesquisa",
    "busque",
    "buscar",
    "busca",
    "procure",
    "procura",
    "toque",
    "tocar",
    "toca",
    "coloque",
    "coloca",
    "abra",
    "abrir",
    "abre",
    "play",
    "por",
    "favor",
    "para",
    "pra",
    "mim",
    "no",
    "na",
    "o",
    "a",
    "um",
    "uma",
    "de",
    "do",
    "da",
    "youtube",
    "music",
    "musica",
    "morreu",
}


def _normalizar(texto: str) -> str:
    sem_acento = "".join(
        letra
        for letra in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(letra) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acento)).strip()


def pedido_explicito(texto: str) -> bool:
    """Pedido na mesma fala para pesquisar ou abrir música no YouTube."""
    norm = _normalizar(texto)
    if "youtube" not in norm:
        return False
    if _RECLAMA.search(norm):
        return False
    tem_music = "youtube music" in norm or ("youtube" in norm and "music" in norm)
    if tem_music:
        return bool(_VERBOS.search(norm) or "musica" in norm)
    return bool(_VERBOS.search(norm) and "musica" in norm)


def consulta(texto: str) -> str:
    """Tira o nome da música ou do artista; o resto da frase não entra na busca."""
    original = texto.strip()
    achado = _MUSICA_DE.search(original)
    if achado:
        nome = achado.group(1)
        nome = re.sub(r"[,.!?].*$", "", nome).strip()
        nome = re.sub(r"\s+no youtube.*$", "", nome, flags=re.IGNORECASE).strip()
        if nome:
            return nome
    palavras = [
        palavra
        for palavra in _normalizar(original).split()
        if palavra not in _LIXO
    ]
    return " ".join(palavras).strip()


def _abrir(url: str) -> bool:
    try:
        if webbrowser.open(url, new=2):
            return True
    except OSError:
        pass
    if hasattr(os, "startfile"):
        try:
            os.startfile(url)  # noqa: S606 — URL de busca pedida pelo senhor
            return True
        except OSError:
            return False
    return False


def tratar(texto: str) -> str | None:
    """Executa o pedido explícito. None quando a fala não pede YouTube Music."""
    if not pedido_explicito(texto):
        return None
    termos = consulta(texto)
    if termos:
        url = _BUSCA + urllib.parse.quote_plus(termos)
        if not _abrir(url):
            return "Não consegui abrir o YouTube Music no navegador."
        return f"Abri a busca de {termos} no YouTube Music."
    if not _abrir(_INICIO):
        return "Não consegui abrir o YouTube Music no navegador."
    return "Abri o YouTube Music."
