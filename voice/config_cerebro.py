"""Modelos e tempos da conversa: nuvem opcional e Ollama de reserva."""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "config" / "cerebro.yaml"

PADROES: dict[str, str | int | float | bool] = {
    "modelo": "qwen3.5:4b",
    "modelo_leve": "qwen3.5:2b",
    "modelo_openultron": "nemotron-mini:latest",
    "segundos_antes_leve": 45,
    "segundos_modelo_leve": 120,
    "segundos_saude": 5,
    "segundos_openjarvis": 60,
    "preferir_openjarvis": False,
    "url_openjarvis": "http://127.0.0.1:8000",
    "url_openultron": "http://127.0.0.1:8001",
    "agente_chat": "simple",
    "max_tokens_chat": 160,
    "aquecer_chat": True,
    "respostas_rapidas": False,
    "revisar_transcricao": True,
    "usar_nuvem": False,
    "segundos_nuvem": 20,
    "modelo_nuvem_nvidia": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "modelo_nuvem_openrouter": "openrouter/free",
}

_CHAVES_INT = {
    "segundos_antes_leve",
    "segundos_modelo_leve",
    "segundos_openjarvis",
    "segundos_saude",
    "segundos_nuvem",
    "max_tokens_chat",
}
_CHAVES_BOOL = {
    "preferir_openjarvis",
    "respostas_rapidas",
    "revisar_transcricao",
    "usar_nuvem",
    "aquecer_chat",
}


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
