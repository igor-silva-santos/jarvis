"""Endereço e tempos do Home Assistant. O token vem só do ambiente."""

from __future__ import annotations

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "config" / "casa.yaml"
VARIAVEL_TOKEN = "JARVIS_HA_TOKEN"

PADROES: dict[str, str | int | float | bool] = {
    "url": "http://127.0.0.1:8123",
    "idioma": "pt-BR",
    "ativo": True,
    "timeout_segundos": 8,
}

_CHAVES_INT = {"timeout_segundos"}
_CHAVES_BOOL = {"ativo"}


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
        elif chave in PADROES:
            dados[chave] = valor
    return dados


def token() -> str:
    return os.environ.get(VARIAVEL_TOKEN, "").strip()


def url_base(cfg: dict[str, str | int | float | bool] | None = None) -> str:
    dados = cfg if cfg is not None else carregar()
    return str(dados["url"]).rstrip("/")
