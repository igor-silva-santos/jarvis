"""Conversa com nuvem gratuita. A chave fica só em variável de ambiente."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any

from voice import redigir

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO_NVIDIA = "nvidia/nemotron-3.5-lightning-30b-a3b"
MODELO_OPENROUTER = "openrouter/free"


def _ligado(valor: object) -> bool:
    if isinstance(valor, bool):
        return valor
    return str(valor).lower() in {"1", "true", "sim", "yes"}


def _chave(nome: str) -> str:
    return os.environ.get(nome, "").strip()


def ativa(cfg: dict[str, str | int | float | bool]) -> bool:
    if not _ligado(cfg.get("usar_nuvem", False)):
        return False
    return bool(_chave("NVIDIA_API_KEY") or _chave("OPENROUTER_API_KEY"))


def status(cfg: dict[str, str | int | float | bool]) -> str:
    if not _ligado(cfg.get("usar_nuvem", False)):
        return "Nuvem desligada; Ollama local fica como agente."
    if _chave("OPENROUTER_API_KEY"):
        return "Nuvem gratuita OpenRouter pronta; Ollama fica de reserva."
    if _chave("NVIDIA_API_KEY"):
        return "Nuvem NVIDIA pronta; Ollama fica de reserva."
    return "Nuvem gratuita sem chave no ambiente; Ollama fica de reserva."


def responder(
    mensagens: list[dict[str, str]],
    cfg: dict[str, str | int | float | bool],
) -> tuple[str | None, str]:
    if not ativa(cfg):
        return None, ""
    limpas = redigir.mensagens(mensagens)
    timeout = float(cfg.get("segundos_nuvem", 20))
    chave_openrouter = _chave("OPENROUTER_API_KEY")
    if chave_openrouter:
        modelo = str(cfg.get("modelo_nuvem_openrouter", MODELO_OPENROUTER))
        texto = _postar(OPENROUTER_URL, chave_openrouter, modelo, limpas, timeout, nvidia=False)
        if texto:
            return texto, "nuvem-openrouter"
    chave_nvidia = _chave("NVIDIA_API_KEY")
    if chave_nvidia:
        modelo = str(cfg.get("modelo_nuvem_nvidia", MODELO_NVIDIA))
        texto = _postar(NVIDIA_URL, chave_nvidia, modelo, limpas, timeout, nvidia=True)
        if texto:
            return texto, "nuvem-nvidia"
    return None, ""


def _postar(
    url: str,
    chave: str,
    modelo: str,
    mensagens: list[dict[str, str]],
    timeout: float,
    *,
    nvidia: bool,
) -> str | None:
    from voice import ferramentas

    historico: list[dict[str, Any]] = [dict(item) for item in mensagens]
    if historico and historico[0].get("role") == "system":
        historico[0]["content"] = str(historico[0].get("content", "")) + (
            "\n\n" + ferramentas.INSTRUCAO_AGENTE
        )
    payload: dict[str, Any] = {
        "model": modelo,
        "messages": historico,
        "stream": False,
        "max_tokens": 160,
        "temperature": 0.3,
        "tools": ferramentas.TOOLS,
        "tool_choice": "auto",
    }
    if nvidia:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    for _ in range(4):
        dados = _enviar(url, chave, payload, timeout)
        if dados is None:
            return None
        escolhas = dados.get("choices") or []
        mensagem = (escolhas[0].get("message") or {}) if escolhas else {}
        chamadas = mensagem.get("tool_calls") or []
        if not chamadas:
            return _extrair(dados)
        historico.append(mensagem)
        for chamada in chamadas:
            funcao = chamada.get("function") or {}
            nome = str(funcao.get("name", ""))
            try:
                argumentos = ferramentas.argumentos_tool(funcao.get("arguments", {}))
                resultado = ferramentas.executar(nome, argumentos)
            except (TypeError, ValueError, json.JSONDecodeError) as erro:
                resultado = f"Não consegui executar essa ferramenta: {erro}."
            historico.append(
                {
                    "role": "tool",
                    "tool_call_id": str(chamada.get("id", "")),
                    "content": str(resultado),
                }
            )
        payload["messages"] = historico
    return None


def _enviar(url: str, chave: str, payload: dict[str, Any], timeout: float) -> dict[str, Any] | None:
    corpo = json.dumps(payload).encode("utf-8")
    pedido = urllib.request.Request(
        url,
        data=corpo,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {chave}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, TimeoutError, json.JSONDecodeError):
        return None


def _extrair(dados: dict[str, Any]) -> str | None:
    escolhas = dados.get("choices") or []
    if not escolhas:
        return None
    mensagem = escolhas[0].get("message") or {}
    bruto = mensagem.get("content", "")
    if isinstance(bruto, list):
        partes = []
        for item in bruto:
            if isinstance(item, dict):
                partes.append(str(item.get("text", "")))
            else:
                partes.append(str(item))
        bruto = " ".join(partes)
    texto = re.sub(r"<think>.*?</think>", "", str(bruto), flags=re.S).strip()
    return texto or None
