"""Cache, geração e fala do briefing matinal."""

from __future__ import annotations

import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from voice import falar, frases_jarvis

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT_JARVIS = RAIZ / "scripts" / "jarvis.ps1"
LIMITE_BRIEFING = 180


def pasta_cache() -> Path:
    base = Path.home() / "AppData" / "Local" / "jarvis-casa" / "cache"
    if sys.platform != "win32":
        base = Path.home() / ".local" / "share" / "jarvis-casa" / "cache"
    return base


def pasta_log() -> Path:
    base = Path.home() / "AppData" / "Local" / "jarvis-casa" / "logs"
    if sys.platform != "win32":
        base = Path.home() / ".local" / "share" / "jarvis-casa" / "logs"
    return base


def arquivo_briefing_hoje() -> Path:
    return pasta_cache() / f"briefing-{date.today().isoformat()}.txt"


def ler_briefing_cache() -> str | None:
    caminho = arquivo_briefing_hoje()
    if not caminho.is_file():
        return None
    texto = caminho.read_text(encoding="utf-8").strip()
    return texto or None


def salvar_briefing_cache(texto: str) -> None:
    pasta_cache().mkdir(parents=True, exist_ok=True)
    arquivo_briefing_hoje().write_text(texto.strip(), encoding="utf-8")


def registrar_erro(categoria: str, detalhe: str) -> None:
    pasta_log().mkdir(parents=True, exist_ok=True)
    caminho = pasta_log() / "escutar.log"
    linha = f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{categoria}] {detalhe}\n"
    with caminho.open("a", encoding="utf-8") as arquivo:
        arquivo.write(linha)


def gerar_briefing() -> tuple[str | None, str | None]:
    if not SCRIPT_JARVIS.is_file():
        return None, "jarvis.ps1 não encontrado"
    comando = [
        "powershell",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT_JARVIS),
        "digest",
        "--text-only",
        "--fresh",
    ]
    try:
        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=LIMITE_BRIEFING,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return None, "timeout ao gerar briefing"
    if resultado.returncode != 0:
        erro = (resultado.stderr or resultado.stdout or "erro desconhecido").strip()
        return None, erro[:300]
    texto = resultado.stdout.strip()
    if not texto:
        return None, "briefing vazio"
    return texto, None


def tratar_bom_dia(falar_aguarde) -> None:
    cache = ler_briefing_cache()
    if cache:
        falar.falar(cache, rapido=False)
        return
    falar_aguarde(frases_jarvis.aviso_preparar_briefing())
    texto, erro = gerar_briefing()
    if texto:
        salvar_briefing_cache(texto)
        falar.falar(texto, rapido=False, mostrar_legenda=False)
        return
    registrar_erro("briefing", erro or "falha")
    falar.falar("Não consegui gerar o briefing agora.", rapido=True)
