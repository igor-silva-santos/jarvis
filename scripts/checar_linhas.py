"""Falha se algum arquivo de código (.py ou .ps1) passar de 350 linhas."""

from __future__ import annotations

import sys
from pathlib import Path

LIMITE = 350
SUFIXOS = (".py", ".ps1")
PASTAS_IGNORADAS = {".venv", ".git", "__pycache__", ".pytest_cache"}


def raiz_do_repositorio() -> Path:
    return Path(__file__).resolve().parent.parent


def listar_codigo(raiz: Path) -> list[Path]:
    arquivos: list[Path] = []
    for caminho in raiz.rglob("*"):
        if caminho.suffix not in SUFIXOS:
            continue
        if any(parte in PASTAS_IGNORADAS for parte in caminho.parts):
            continue
        arquivos.append(caminho)
    return sorted(arquivos)


def contar_linhas(caminho: Path) -> int:
    texto = caminho.read_text(encoding="utf-8")
    if texto == "":
        return 0
    return len(texto.splitlines())


def acima_do_limite(raiz: Path, limite: int = LIMITE) -> list[tuple[Path, int]]:
    encontrados: list[tuple[Path, int]] = []
    for caminho in listar_codigo(raiz):
        total = contar_linhas(caminho)
        if total > limite:
            encontrados.append((caminho, total))
    return encontrados


def main() -> int:
    raiz = raiz_do_repositorio()
    violacoes = acima_do_limite(raiz)
    if not violacoes:
        print(f"OK: nenhum arquivo de código acima de {LIMITE} linhas.")
        return 0
    print(f"FALHA: {len(violacoes)} arquivo(s) de código acima de {LIMITE} linhas.")
    for caminho, total in violacoes:
        print(f"{caminho.relative_to(raiz)}: {total} linhas")
    return 1


if __name__ == "__main__":
    sys.exit(main())
