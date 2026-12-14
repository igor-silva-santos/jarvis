"""Legendas no console e em arquivo para monitorar o que o JARVIS fala."""

from __future__ import annotations

import sys
import time
from pathlib import Path

LARGURA = 56


def pasta_legenda() -> Path:
    base = Path.home() / "AppData" / "Local" / "jarvis-casa"
    if sys.platform != "win32":
        base = Path.home() / ".local" / "share" / "jarvis-casa"
    return base


def arquivo_legenda() -> Path:
    return pasta_legenda() / "legenda-atual.txt"


def mostrar_metricas(
    segundos_ia: float,
    segundos_voz: float,
    segundos_ouvir: float = 0.0,
    segundos_total: float = 0.0,
) -> None:
    texto = (
        f"Ouvir: {segundos_ouvir:.1f} s | IA: {segundos_ia:.1f} s | "
        f"Voz: {segundos_voz:.1f} s | Total: {segundos_total:.1f} s"
    )
    hora = time.strftime("%H:%M:%S")
    print(f"\n--- {texto} ---\n", flush=True)
    pasta_legenda().mkdir(parents=True, exist_ok=True)
    with arquivo_legenda().open("a", encoding="utf-8") as saida:
        saida.write(f"{hora} | MÉTRICA | {texto}\n")


def mostrar(origem: str, texto: str) -> None:
    limpo = " ".join(texto.split())
    if not limpo:
        return
    hora = time.strftime("%H:%M:%S")
    titulo = origem.strip().upper()
    barra = "=" * LARGURA
    bloco = f"{barra}\n  {titulo} ({hora})\n  {limpo}\n{barra}"
    print(f"\n{bloco}\n", flush=True)
    pasta_legenda().mkdir(parents=True, exist_ok=True)
    linha = f"{hora} | {titulo} | {limpo}\n"
    with arquivo_legenda().open("a", encoding="utf-8") as saida:
        saida.write(linha)
