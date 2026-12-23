"""Lê chamada de ferramenta em JSON quando o modelo não usa tool_calls nativo."""

from __future__ import annotations

import json
import re
from typing import Any

_BLOCO = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_OBJETO = re.compile(r"\{[^{}]*\}", re.DOTALL)


def _como_dict(valor: object) -> dict[str, Any] | None:
    if isinstance(valor, dict):
        return valor
    if isinstance(valor, str) and valor.strip():
        try:
            dados = json.loads(valor)
        except json.JSONDecodeError:
            return None
        if isinstance(dados, dict):
            return dados
    return None


def _nome_e_args(dados: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    nome = dados.get("ferramenta") or dados.get("name") or dados.get("tool")
    if not isinstance(nome, str) or not nome.strip():
        funcao = dados.get("function")
        if isinstance(funcao, dict):
            return _nome_e_args(funcao)
        return None
    bruto = dados.get("argumentos", dados.get("arguments", dados.get("args", {})))
    argumentos = _como_dict(bruto) or {}
    return nome.strip(), argumentos


def _candidatos(texto: str) -> list[str]:
    blocos = [achado.group(1) for achado in _BLOCO.finditer(texto)]
    if blocos:
        return blocos
    limpo = texto.strip()
    if limpo.startswith("{") and limpo.endswith("}"):
        return [limpo]
    return [achado.group(0) for achado in _OBJETO.finditer(texto)]


def extrair_chamadas(texto: str) -> list[dict[str, Any]]:
    """Devolve tool_calls no formato do Ollama, ou lista vazia."""
    if not texto or not texto.strip():
        return []
    for bruto in _candidatos(texto):
        try:
            dados = json.loads(bruto)
        except json.JSONDecodeError:
            continue
        if not isinstance(dados, dict):
            continue
        if "resposta" in dados and not (
            dados.get("ferramenta") or dados.get("name") or dados.get("tool")
        ):
            continue
        par = _nome_e_args(dados)
        if par is None:
            continue
        nome, argumentos = par
        return [{"function": {"name": nome, "arguments": argumentos}}]
    return []


def extrair_resposta(texto: str) -> str | None:
    limpo = texto.strip()
    if not (limpo.startswith("{") and limpo.endswith("}")):
        return None
    try:
        dados = json.loads(limpo)
    except json.JSONDecodeError:
        return None
    if isinstance(dados, dict):
        resposta = dados.get("resposta")
        if isinstance(resposta, str) and resposta.strip():
            return resposta.strip()
    return None


def parece_recusa_sem_inspecao(texto: str) -> bool:
    baixo = texto.lower()
    marcas = (
        "receio não dispor",
        "receio nao dispor",
        "não tenho acesso",
        "nao tenho acesso",
        "não consigo verificar",
        "nao consigo verificar",
        "não disponho",
        "nao disponho",
    )
    return any(marca in baixo for marca in marcas)
