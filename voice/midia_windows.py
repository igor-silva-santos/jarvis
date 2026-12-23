"""Consulta a sessão de mídia ativa do Windows."""

from __future__ import annotations

import asyncio
import importlib.util
import subprocess
import sys


def faixa_atual() -> str:
    if sys.platform != "win32":
        return "A consulta de faixa está disponível somente no Windows."
    try:
        titulo, artista, aplicativo, estado = asyncio.run(_ler_sessao())
    except ImportError:
        return "A consulta de mídia do Windows ainda não foi instalada neste JARVIS."
    except (OSError, RuntimeError, AttributeError):
        return "Não consegui consultar a sessão de mídia do Windows, senhor."
    if not titulo:
        return "Não encontrei uma faixa identificada na sessão de mídia ativa, senhor."
    detalhes = f" por {artista}" if artista else ""
    origem = f" no {aplicativo}" if aplicativo else ""
    situacao = "Está tocando" if estado == "PLAYING" else "Está pausado"
    return f"{situacao}: {titulo}{detalhes}{origem}, senhor."


def preparar() -> str:
    """Instala o projetor WinRT no venv na primeira inicialização, quando necessário."""
    if sys.platform != "win32":
        return "Consulta de faixa do Windows indisponível nesta plataforma."
    if _projetor_disponivel():
        return "Consulta de faixa do Windows pronta."
    try:
        resultado = subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "winrt-Windows.Media.Control",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            creationflags=int(getattr(subprocess, "CREATE_NO_WINDOW", 0)),
        )
    except (OSError, subprocess.TimeoutExpired):
        return "Não consegui preparar a consulta de faixa do Windows."
    if resultado.returncode == 0 and _projetor_disponivel():
        return "Consulta de faixa do Windows instalada e pronta."
    return "Consulta de faixa do Windows indisponível; o JARVIS seguirá com as outras funções."


async def _ler_sessao() -> tuple[str, str, str, str]:
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    )

    manager = await MediaManager.request_async()
    session = manager.get_current_session()
    if session is None:
        return "", "", "", ""
    properties = await session.try_get_media_properties_async()
    playback = session.get_playback_info()
    status = str(getattr(getattr(playback, "playback_status", None), "name", ""))
    return (
        str(getattr(properties, "title", "") or "").strip(),
        str(getattr(properties, "artist", "") or "").strip(),
        str(getattr(session, "source_app_user_model_id", "") or "").strip(),
        status,
    )


def _projetor_disponivel() -> bool:
    try:
        return importlib.util.find_spec("winrt.windows.media.control") is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False
