"""Procura atalhos e executáveis instalados, sem abrir nada."""

from __future__ import annotations

import os
import re
import shutil
import unicodedata
from pathlib import Path


def normalizar_nome(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acento)).strip()


_IGNORAR_EXE = {
    "uninstall",
    "unins000",
    "setup",
    "update",
    "crashreporter",
    "helper",
}


def pastas_atalhos() -> list[Path]:
    pastas: list[Path] = []
    for chave in ("ProgramData", "AppData"):
        base = os.environ.get(chave)
        if base:
            pastas.append(Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs")
    perfil = os.environ.get("USERPROFILE")
    publico = os.environ.get("PUBLIC")
    if perfil:
        pastas.append(Path(perfil) / "Desktop")
        pastas.append(Path(perfil) / "OneDrive" / "Desktop")
    if publico:
        pastas.append(Path(publico) / "Desktop")
    return pastas


def _pontuar(consulta: str, haste: str) -> int:
    if not consulta or not haste:
        return 0
    if haste == consulta:
        return 100
    if haste.startswith(consulta) or consulta.startswith(haste):
        return 80
    if consulta in haste:
        return 60
    if haste in consulta and len(haste) >= 4:
        return 40
    partes = [p for p in consulta.split() if len(p) >= 3]
    if partes and all(p in haste for p in partes):
        return 50
    return 0


def _atalhos() -> list[Path]:
    achados: list[Path] = []
    for pasta in pastas_atalhos():
        if not pasta.is_dir():
            continue
        try:
            achados.extend(pasta.rglob("*.lnk"))
        except OSError:
            continue
    return achados


def achar_atalho(nome: str) -> str | None:
    consulta = normalizar_nome(nome)
    if len(consulta) < 2:
        return None
    melhor: tuple[int, int, Path] | None = None
    for atalho in _atalhos():
        haste = normalizar_nome(atalho.stem)
        pontos = _pontuar(consulta, haste)
        if pontos <= 0:
            continue
        candidato = (pontos, -len(haste), atalho)
        if melhor is None or candidato[:2] > melhor[:2]:
            melhor = candidato
    return str(melhor[2]) if melhor is not None else None


def _raizes_instalacao() -> list[Path]:
    raizes: list[Path] = []
    for chave in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA", "APPDATA"):
        bruto = os.environ.get(chave)
        if bruto:
            raizes.append(Path(bruto))
    return raizes


def _exe_na_pasta(pasta: Path, consulta: str) -> str | None:
    try:
        arquivos = list(pasta.glob("*.exe")) + list(pasta.glob("*/*.exe"))
    except OSError:
        return None
    melhor: tuple[int, Path] | None = None
    for exe in arquivos:
        haste = normalizar_nome(exe.stem)
        if haste in _IGNORAR_EXE:
            continue
        pontos = _pontuar(consulta, haste)
        if pontos <= 0 and consulta not in normalizar_nome(pasta.name):
            continue
        if pontos <= 0:
            pontos = 30
        if melhor is None or pontos > melhor[0]:
            melhor = (pontos, exe)
    return str(melhor[1]) if melhor is not None else None


def achar_exe_comum(nome: str) -> str | None:
    consulta = normalizar_nome(nome)
    if len(consulta) < 2:
        return None
    direto = shutil.which(consulta) or shutil.which(f"{consulta}.exe")
    if direto:
        return direto
    compacto = consulta.replace(" ", "")
    if compacto != consulta:
        direto = shutil.which(compacto) or shutil.which(f"{compacto}.exe")
        if direto:
            return direto
    for raiz in _raizes_instalacao():
        if not raiz.is_dir():
            continue
        try:
            filhos = list(raiz.iterdir())
        except OSError:
            continue
        for filho in filhos:
            haste = normalizar_nome(filho.name)
            if _pontuar(consulta, haste) <= 0 and consulta not in haste:
                continue
            if filho.is_file() and filho.suffix.lower() == ".exe":
                return str(filho)
            if filho.is_dir():
                achado = _exe_na_pasta(filho, consulta)
                if achado:
                    return achado
    return None


def candidatos(nome: str, limite: int = 8) -> list[str]:
    consulta = normalizar_nome(nome)
    vistos: set[str] = set()
    lista: list[tuple[int, str]] = []
    for atalho in _atalhos():
        haste = atalho.stem.strip()
        pontos = _pontuar(consulta, normalizar_nome(haste)) if consulta else 1
        if consulta and pontos <= 0:
            continue
        chave = normalizar_nome(haste)
        if chave in vistos:
            continue
        vistos.add(chave)
        lista.append((pontos, haste))
    lista.sort(key=lambda item: (-item[0], item[1].lower()))
    return [nome_item for _pontos, nome_item in lista[:limite]]
