"""Encaminha o pedido ao OpenJarvis ou ao OpenUltron por HTTP local."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from voice import http_local
from voice.config_cerebro import carregar
from voice.relogio_local import (
    FUSO,
    ajustar_resposta,
    contexto_sistema,
    pedido_com_relogio,
)

_PADRAO = {
    "jarvis": "http://127.0.0.1:8000",
    "ultron": "http://127.0.0.1:8001",
}
_SAUDE_S = 5.0
_CHAT_S = 60.0


def _base(cerebro: str, cfg: dict[str, str | int | float | bool] | None = None) -> str:
    dados = cfg if cfg is not None else carregar()
    chave = "url_openultron" if cerebro == "ultron" else "url_openjarvis"
    bruto = str(dados.get(chave) or _PADRAO.get(cerebro, _PADRAO["jarvis"]))
    return bruto.rstrip("/")


def url_saude(cerebro: str, cfg: dict[str, str | int | float | bool] | None = None) -> str:
    return f"{_base(cerebro, cfg)}/health"


def url_chat(cerebro: str, cfg: dict[str, str | int | float | bool] | None = None) -> str:
    return f"{_base(cerebro, cfg)}/v1/chat/completions"


def nome_falado(cerebro: str) -> str:
    return "OpenUltron" if cerebro == "ultron" else "OpenJarvis"


def _timeout_saude(cfg: dict[str, str | int | float | bool]) -> float:
    return float(cfg.get("segundos_saude", _SAUDE_S))


def _modelo(cerebro: str, cfg: dict[str, str | int | float | bool]) -> str:
    if cerebro == "ultron":
        return str(cfg.get("modelo_openultron") or "nemotron-mini:latest")
    return str(cfg.get("modelo", "qwen3.5:4b"))


def no_ar(cerebro: str, cfg: dict[str, str | int | float | bool] | None = None) -> bool:
    """Consulta GET /health. O motor multi pode levar mais de 1 s (Ollama /api/tags)."""
    dados = cfg if cfg is not None else carregar()
    limite = _timeout_saude(dados)
    url = url_saude(cerebro, dados)
    for _ in range(2):
        try:
            with http_local.abrir(url, timeout=limite) as resposta:
                if getattr(resposta, "status", 200) == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            continue
    return False


def _extrair(dados: dict[str, Any]) -> str | None:
    escolhas = dados.get("choices") or []
    if not escolhas:
        return None
    mensagem = escolhas[0].get("message") or {}
    texto = str(mensagem.get("content", "")).strip()
    return texto or None


def _porta(cerebro: str) -> str:
    return "8001" if cerebro == "ultron" else "8000"


def _fora_do_ar(cerebro: str) -> str:
    return (
        f"{nome_falado(cerebro)} não está no ar em 127.0.0.1:{_porta(cerebro)}. "
        "Suba os cérebros e chame de novo."
    )


def _agente(cfg: dict[str, str | int | float | bool]) -> str:
    return str(cfg.get("agente_chat") or "simple")


def _max_tokens(cfg: dict[str, str | int | float | bool]) -> int:
    try:
        return int(cfg.get("max_tokens_chat", 160))
    except (TypeError, ValueError):
        return 160


def montar_corpo(
    cerebro: str,
    pedido: str,
    historico: list[dict[str, str]],
    cfg: dict[str, str | int | float | bool] | None = None,
) -> dict[str, Any]:
    dados = cfg if cfg is not None else carregar()
    return {
        "model": _modelo(cerebro, dados),
        "messages": [
            {"role": "system", "content": contexto_sistema(cerebro=cerebro)},
            *historico,
            {"role": "user", "content": pedido_com_relogio(pedido, cerebro=cerebro)},
        ],
        "stream": False,
        "temperature": 0.2,
        "max_tokens": _max_tokens(dados),
        "agent": _agente(dados),
    }


def perguntar(
    cerebro: str,
    pedido: str,
    historico: list[dict[str, str]],
    *,
    timeout: float | None = None,
) -> tuple[str | None, str]:
    """Devolve (resposta, diagnóstico). Reconsulta /health e ainda tenta o chat."""
    cfg = carregar()
    vivo = no_ar(cerebro, cfg)
    limite = float(
        timeout if timeout is not None else cfg.get("segundos_openjarvis", _CHAT_S)
    )
    if not vivo:
        limite = min(limite, 12.0)
    corpo = montar_corpo(cerebro, pedido, historico, cfg)
    pedido_http = urllib.request.Request(
        url_chat(cerebro, cfg),
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-OpenJarvis-Timezone": FUSO,
        },
        method="POST",
    )
    try:
        with http_local.abrir(pedido_http, timeout=limite) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        return None, f"{nome_falado(cerebro)} recusou o pedido (HTTP {erro.code})."
    except (urllib.error.URLError, OSError, TimeoutError, json.JSONDecodeError):
        if not vivo:
            return None, _fora_do_ar(cerebro)
        return None, f"{nome_falado(cerebro)} não respondeu a tempo."
    texto = _extrair(dados if isinstance(dados, dict) else {})
    if not texto:
        return None, f"{nome_falado(cerebro)} devolveu uma resposta vazia."
    return ajustar_resposta(pedido, texto), ""


def aquecer_chat(cerebro: str) -> bool:
    """Pergunta mínima para o modelo já estar carregado no primeiro pedido real."""
    cfg = carregar()
    if not bool(cfg.get("aquecer_chat", True)):
        return False
    if not no_ar(cerebro, cfg):
        return False
    texto, _diagnostico = perguntar(
        cerebro,
        "Responda só: pronto.",
        [],
        timeout=float(cfg.get("segundos_openjarvis", _CHAT_S)),
    )
    return bool(texto)
