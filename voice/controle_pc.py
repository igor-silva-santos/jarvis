"""Ações diretas e limitadas do JARVIS no computador Windows."""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
import unicodedata
import urllib.parse
import webbrowser

from voice.alvo_programa import limpar_alvo, resolver

_SITES = {
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "email": "https://mail.google.com",
    "e mail": "https://mail.google.com",
    "agenda": "https://calendar.google.com",
    "calendario": "https://calendar.google.com",
    "tarefas": "https://tasks.google.com",
    "youtube": "https://www.youtube.com",
}
_VERBOS_ABRIR = (
    "abra ",
    "abrir ",
    "abre ",
    "inicie ",
    "iniciar ",
    "inicia ",
    "rode ",
    "executa ",
    "executar ",
    "liga ",
    "ligar ",
)
_VERBOS_PESQUISA = (
    "pesquise ",
    "pesquisar ",
    "pesquisa ",
    "busque ",
    "buscar ",
    "busca ",
    "procura ",
    "procure ",
    "google ",
)


def normalizar(texto: str) -> str:
    sem_acentos = "".join(
        letra
        for letra in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(letra) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acentos)).strip()


def _comando_sem_ativacao(texto: str) -> str:
    frase = normalizar(texto)
    frase = re.sub(r"^(jarvis|jervis|jarves|javes)\s+", "", frase)
    frase = re.sub(r"\s+(jarvis|jervis|jarves|javes)$", "", frase)
    return frase.strip()


def e_da_pc(texto: str) -> bool:
    frase = _comando_sem_ativacao(texto)
    if re.search(r"\b(abre|abra|abrir|inicie|iniciar|executa|executar)\b", frase):
        return True
    return any(frase.startswith(verbo) for verbo in (*_VERBOS_ABRIR, *_VERBOS_PESQUISA))


def _verbo_abrir(frase: str) -> str | None:
    for verbo in _VERBOS_ABRIR:
        if frase.startswith(verbo):
            return verbo
    achado = re.search(
        r"\b(abre|abra|abrir|inicie|iniciar|inicia|rode|executa|executar|liga|ligar)\s+(.+)$",
        frase,
    )
    if achado:
        return achado.group(1) + " "
    return None


def pesquisar(consulta: str) -> str:
    termos = consulta.strip()
    if not termos:
        return "Diga o que devo pesquisar, senhor."
    endereco = "https://www.google.com/search?q=" + urllib.parse.quote_plus(termos)
    return _abrir_site(endereco, "os resultados da pesquisa")


def abrir_aplicativo(alvo_bruto: str) -> str:
    alvo = limpar_alvo(alvo_bruto)
    if not alvo:
        return "Diga qual programa devo abrir, senhor."
    if alvo in _SITES:
        return _abrir_site(_SITES[alvo], alvo)
    caminho = resolver(alvo)
    if caminho is None:
        return f"Não encontrei {alvo} neste computador, senhor."
    try:
        _disparar(caminho)
    except OSError:
        return f"Não consegui abrir {alvo}, senhor."
    return f"Abrindo {alvo}, senhor."


def tratar(texto: str) -> str | None:
    frase = _comando_sem_ativacao(texto)
    for verbo in _VERBOS_PESQUISA:
        if frase.startswith(verbo):
            consulta = frase[len(verbo) :].strip()
            consulta = re.sub(r"^(no google|na internet|na web|sobre)\s+", "", consulta)
            return pesquisar(consulta)

    verbo = _verbo_abrir(frase)
    if verbo is None:
        return None
    if frase.startswith(verbo):
        bruto = frase[len(verbo) :].strip()
    else:
        bruto = re.sub(
            r"^.*\b(abre|abra|abrir|inicie|iniciar|inicia|rode|executa|executar|liga|ligar)\s+",
            "",
            frase,
        )
    return abrir_aplicativo(bruto)


def _disparar(caminho: str) -> None:
    if hasattr(os, "startfile") and (caminho.lower().endswith(".lnk") or os.path.isfile(caminho)):
        os.startfile(caminho)  # noqa: S606 — atalho ou exe local pedido pelo senhor
        return
    subprocess.Popen([caminho], close_fds=True)


def _abrir_site(endereco: str, nome: str) -> str:
    try:
        abriu = webbrowser.open(endereco, new=2)
    except OSError:
        abriu = False
    if not abriu:
        return "Não consegui abrir o navegador, senhor."
    return f"Abrindo {nome}, senhor."


def controlar_midia(acao: str) -> str:
    teclas = {"next": 0xB0, "previous": 0xB1, "play_pause": 0xB3}
    nomes = {"next": "próxima", "previous": "anterior", "play_pause": "reprodução"}
    tecla = teclas.get(acao)
    if tecla is None:
        return "Não reconheci a ação de mídia, senhor."
    if os.name != "nt":
        return "Não consegui controlar a música neste computador, senhor."
    try:
        ctypes.windll.user32.keybd_event(tecla, 0, 0, 0)
        ctypes.windll.user32.keybd_event(tecla, 0, 0x0002, 0)
    except (AttributeError, OSError):
        return "Não consegui controlar a mídia, senhor."
    if acao == "next":
        return "Avançando para a próxima música, senhor."
    if acao == "play_pause":
        return "Alternando a reprodução, senhor."
    return f"Avançando para a faixa {nomes[acao]}, senhor."
