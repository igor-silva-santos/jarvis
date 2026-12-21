"""Cliente HTTP do Home Assistant. O token não é gravado nem registrado."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from voice.config_casa import carregar, token, url_base


def _cabecalhos() -> dict[str, str] | None:
    chave = token()
    if not chave:
        return None
    return {
        "Authorization": f"Bearer {chave}",
        "Content-Type": "application/json",
    }


def api_no_ar(timeout: float = 1.5) -> bool:
    cabecalhos = _cabecalhos()
    if cabecalhos is None:
        return False
    pedido = urllib.request.Request(f"{url_base()}/api/", headers=cabecalhos, method="GET")
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            return resposta.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def fala_da_resposta(dados: dict[str, Any]) -> str | None:
    resposta = dados.get("response") or {}
    fala = resposta.get("speech") or {}
    plano = fala.get("plain") or {}
    texto = str(plano.get("speech") or "").strip()
    return texto or None


def processar(texto: str) -> tuple[str | None, str]:
    """Envia a frase ao Assist. Devolve (fala, diagnóstico)."""
    cfg = carregar()
    if not bool(cfg.get("ativo", True)):
        return None, "O controle da casa está desligado neste Jarvis, senhor."
    cabecalhos = _cabecalhos()
    if cabecalhos is None:
        return None, (
            "Falta o token do Home Assistant, senhor. Defina JARVIS_HA_TOKEN fora do repositório."
        )
    if not api_no_ar():
        return None, "O Home Assistant não está respondendo, senhor."
    corpo = json.dumps({"text": texto, "language": str(cfg.get("idioma", "pt-BR"))}).encode("utf-8")
    pedido = urllib.request.Request(
        f"{url_base(cfg)}/api/conversation/process",
        data=corpo,
        headers=cabecalhos,
        method="POST",
    )
    timeout = float(cfg.get("timeout_segundos", 8))
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return None, "Não consegui falar com a casa agora, senhor."
    if not isinstance(dados, dict):
        return None, "A casa respondeu de um jeito que eu não entendi, senhor."
    fala = fala_da_resposta(dados)
    if not fala:
        return None, "A casa não devolveu uma resposta falada, senhor."
    return fala, ""
