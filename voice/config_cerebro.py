"""Modelos e tempos para conversa local (Ollama)."""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "config" / "cerebro.yaml"

PADROES: dict[str, str | int | float | bool] = {
    "modelo": "qwen3.5:4b",
    "modelo_leve": "qwen3.5:2b",
    "segundos_antes_leve": 45,
    "segundos_modelo_leve": 120,
    "segundos_openjarvis": 25,
    "preferir_openjarvis": True,
    "respostas_rapidas": True,
    "revisar_transcricao": True,
}

_CHAVES_INT = {"segundos_antes_leve", "segundos_modelo_leve", "segundos_openjarvis"}
_CHAVES_BOOL = {"preferir_openjarvis", "respostas_rapidas", "revisar_transcricao"}


def _parse_bool(valor: str) -> bool:
    return valor.lower() in {"1", "true", "sim", "yes"}


def carregar(caminho: Path = ARQUIVO) -> dict[str, str | int | float | bool]:
    dados: dict[str, str | int | float | bool] = dict(PADROES)
    if not caminho.exists():
        return dados
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        texto = linha.split("#", 1)[0].strip()
        if ":" not in texto:
            continue
        chave, valor = texto.split(":", 1)
        chave = chave.strip()
        valor = valor.strip()
        if chave in _CHAVES_INT:
            dados[chave] = int(valor)
        elif chave in _CHAVES_BOOL:
            dados[chave] = _parse_bool(valor)
        else:
            dados[chave] = valor
    return dados
