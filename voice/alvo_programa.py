"""Limpa o português falado e acha o executável ou o atalho do programa."""

from __future__ import annotations

import os
import re
import shutil
import unicodedata
from pathlib import Path

from voice import buscar_programa

_ALIAS = {
    "epic": "epic games",
    "epic games": "epic games",
    "epicgames": "epic games",
    "epic games launcher": "epic games",
    "launcher da epic": "epic games",
    "launcher epic": "epic games",
    "steam": "steam",
    "discord": "discord",
    "chrome": "chrome",
    "google chrome": "chrome",
    "edge": "edge",
    "microsoft edge": "edge",
    "firefox": "firefox",
    "spotify": "spotify",
    "whatsapp": "whatsapp",
    "telegram": "telegram",
    "bloco de notas": "bloco de notas",
    "notepad": "bloco de notas",
    "calculadora": "calculadora",
    "calc": "calculadora",
    "explorador": "explorador de arquivos",
    "explorador de arquivos": "explorador de arquivos",
    "arquivos": "explorador de arquivos",
    "vs code": "vscode",
    "vscode": "vscode",
    "visual studio code": "vscode",
    "code": "vscode",
    "word": "word",
    "excel": "excel",
    "outlook": "outlook",
    "obs": "obs",
    "obs studio": "obs",
}

_EXE = {
    "epic games": "EpicGamesLauncher.exe",
    "steam": "steam.exe",
    "discord": "Discord.exe",
    "chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",
    "spotify": "Spotify.exe",
    "whatsapp": "WhatsApp.exe",
    "telegram": "Telegram.exe",
    "bloco de notas": "notepad.exe",
    "calculadora": "calc.exe",
    "explorador de arquivos": "explorer.exe",
    "vscode": "code.exe",
    "word": "winword.exe",
    "excel": "excel.exe",
    "outlook": "outlook.exe",
    "obs": "obs64.exe",
}

_CAMINHOS = {
    "epic games": (
        r"%ProgramFiles%\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe",
        r"%ProgramFiles(x86)%\Epic Games\Launcher\Portal\Binaries\Win32\EpicGamesLauncher.exe",
        r"%ProgramFiles(x86)%\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe",
    ),
    "steam": (
        r"%ProgramFiles(x86)%\Steam\steam.exe",
        r"%ProgramFiles%\Steam\steam.exe",
    ),
    "discord": (
        r"%LocalAppData%\Discord\Update\Discord.exe",
        r"%LocalAppData%\Discord\app-1.0.0\Discord.exe",
    ),
    "chrome": (
        r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
        r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
        r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
    ),
    "spotify": (r"%AppData%\Spotify\Spotify.exe",),
    "whatsapp": (r"%LocalAppData%\WhatsApp\WhatsApp.exe",),
    "telegram": (r"%AppData%\Telegram Desktop\Telegram.exe",),
    "obs": (
        r"%ProgramFiles%\obs-studio\bin\64bit\obs64.exe",
        r"%ProgramFiles(x86)%\obs-studio\bin\64bit\obs64.exe",
    ),
}

_RECHEIOS = (
    r"^(pra|para) mim\s+",
    r"^(o|a|os|as)\s+",
    r"^(programa|aplicativo|app|software|launcher)\s+(da|do|de|das|dos)?\s*",
    r"^(da|do|de)\s+",
)


def normalizar_nome(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acento)).strip()


def limpar_alvo(alvo: str) -> str:
    """Tira 'pra mim', 'o programa da' e artigos até sobrar o nome."""
    frase = normalizar_nome(alvo)
    frase = re.sub(r"\s+(pra mim|para mim|agora|por favor)$", "", frase)
    mudou = True
    while frase and mudou:
        mudou = False
        for padrao in _RECHEIOS:
            novo = re.sub(padrao, "", frase).strip()
            if novo != frase:
                frase = novo
                mudou = True
    return _ALIAS.get(frase, frase)


def _expandir(caminho: str) -> Path:
    return Path(os.path.expandvars(caminho))


def _atalho_no_menu(nome: str) -> str | None:
    return buscar_programa.achar_atalho(nome)


def resolver(alvo: str) -> str | None:
    """Devolve um caminho ou nome de executável, ou None se não achar."""
    nome = limpar_alvo(alvo)
    if not nome:
        return None
    canonico = _ALIAS.get(nome, nome)
    for bruto in _CAMINHOS.get(canonico, ()):
        caminho = _expandir(bruto)
        if caminho.is_file():
            return str(caminho)
    exe = _EXE.get(canonico)
    if exe:
        achado = shutil.which(exe)
        if achado:
            return achado
    for candidato in (canonico, nome, exe or ""):
        if not candidato:
            continue
        atalho = buscar_programa.achar_atalho(candidato)
        if atalho:
            return atalho
        comum = buscar_programa.achar_exe_comum(candidato)
        if comum:
            return comum
    return None


def listar_parecidos(alvo: str, limite: int = 8) -> list[str]:
    nome = limpar_alvo(alvo) or alvo
    return buscar_programa.candidatos(nome, limite=limite)
