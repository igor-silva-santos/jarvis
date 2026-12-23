"""Persona JARVIS (MCU em PT-BR) para o loop de voz e o OpenJarvis."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "personas" / "jarvis-pt.md"

_FALLBACK_VOZ = (
    "Você é o JARVIS, agente pessoal do Igor. Português do Brasil, tom formal, "
    "trate por senhor, frases curtas para voz. Use ferramentas para inspecionar o PC. "
    "Nunca afirme uma ação que a ferramenta não confirmou."
)


def _ler_markdown() -> str:
    if not ARQUIVO.is_file():
        return ""
    return ARQUIVO.read_text(encoding="utf-8").strip()


def _secao(markdown: str, titulo: str) -> str | None:
    padrao = rf"## {titulo}\s*\n(.*?)(?=\n## |\Z)"
    achado = re.search(padrao, markdown, flags=re.DOTALL | re.IGNORECASE)
    if not achado:
        return None
    return achado.group(1).strip()


def texto_modo_voz() -> str:
    bruto = _ler_markdown()
    if not bruto:
        return _FALLBACK_VOZ
    secao = _secao(bruto, "Modo voz")
    return secao or bruto


def instrucao_sistema(relogio: str) -> str:
    nucleo = texto_modo_voz()
    return f"{nucleo}\n\nRelógio do computador do senhor (única fonte para hora e data): {relogio}."


def caminho_persona() -> Path:
    return ARQUIVO
