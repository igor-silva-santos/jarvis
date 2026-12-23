"""Inicializa e verifica o Ollama local antes de abrir o loop de voz."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:11434"


def preparar(modelo: str, *, espera: float = 20.0) -> str:
    """Sobe o servidor se necessário e garante que o modelo principal existe."""
    versao = _versao()
    if versao is None:
        executavel = _executavel()
        if executavel is None:
            return "Ollama não foi encontrado no computador."
        try:
            _iniciar(executavel)
        except OSError as erro:
            return f"NÃ£o consegui iniciar o Ollama: {erro}."
        limite = time.monotonic() + espera
        while versao is None and time.monotonic() < limite:
            time.sleep(0.5)
            versao = _versao()
        if versao is None:
            return "Tentei iniciar o Ollama, mas o servidor local não respondeu."

    dados = _get("/api/tags")
    nomes = {
        str(item.get("name", ""))
        for item in (dados or {}).get("models", [])
        if isinstance(item, dict)
    }
    if modelo not in nomes:
        executavel = _executavel()
        if executavel is None:
            return f"Ollama {versao} iniciou, mas não encontrei o executável para obter {modelo}."
        print(f"Preparando o modelo {modelo} no Ollama; isso pode levar alguns minutos.")
        try:
            resultado = subprocess.run(
                [str(executavel), "pull", modelo],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=900,
                creationflags=_sem_janela(),
            )
        except (OSError, subprocess.TimeoutExpired):
            return f"Ollama {versao} iniciou, mas não consegui preparar o modelo {modelo}."
        if resultado.returncode != 0:
            detalhe = (resultado.stderr or resultado.stdout or "falha no download").strip()
            return f"Ollama {versao} iniciou, mas não consegui obter {modelo}: {detalhe[:180]}"
    return f"Ollama {versao} pronto; modelo {modelo} disponível."


def _versao() -> str | None:
    dados = _get("/api/version")
    if not dados:
        return None
    return str(dados.get("version", "desconhecida"))


def _get(caminho: str) -> dict | None:
    pedido = urllib.request.Request(BASE + caminho, method="GET")
    try:
        with urllib.request.urlopen(pedido, timeout=1.2) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
        return dados if isinstance(dados, dict) else None
    except (urllib.error.URLError, OSError, TimeoutError, json.JSONDecodeError):
        return None


def _executavel() -> Path | None:
    encontrado = shutil.which("ollama")
    if encontrado:
        return Path(encontrado)
    if sys.platform == "win32":
        local = Path(os.environ.get("LOCALAPPDATA", ""))
        candidato = local / "Programs" / "Ollama" / "ollama.exe"
        if candidato.is_file():
            return candidato
    return None


def _iniciar(executavel: Path) -> None:
    subprocess.Popen(
        [str(executavel), "serve"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
        creationflags=_sem_janela(),
    )


def _sem_janela() -> int:
    return int(getattr(subprocess, "CREATE_NO_WINDOW", 0)) if sys.platform == "win32" else 0
