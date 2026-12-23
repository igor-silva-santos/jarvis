"""Ciclo do agente local: o modelo escolhe ferramentas e lê o resultado."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from voice import ferramentas, plano_ferramenta

Enviar = Callable[[str, dict[str, Any], float], dict[str, Any] | None]


def _payload(modelo: str, mensagens: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "model": modelo,
        "messages": mensagens,
        "tools": ferramentas.TOOLS,
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {"num_predict": 220, "temperature": 0.2},
    }


def _executar_chamadas(mensagens: list[dict[str, Any]], chamadas: list[dict[str, Any]]) -> None:
    for chamada in chamadas:
        funcao = chamada.get("function") or {}
        nome = str(funcao.get("name", ""))
        try:
            argumentos = ferramentas.argumentos_tool(funcao.get("arguments", {}))
            resultado = ferramentas.executar(nome, argumentos)
        except (TypeError, ValueError, json.JSONDecodeError) as erro:
            resultado = f"Não consegui executar essa ferramenta: {erro}."
        mensagens.append({"role": "tool", "tool_name": nome, "content": str(resultado)})


def _chamadas_da_mensagem(mensagem: dict[str, Any]) -> list[dict[str, Any]]:
    nativas = mensagem.get("tool_calls") or []
    if nativas:
        return list(nativas)
    texto = str(mensagem.get("content", "")).strip()
    return plano_ferramenta.extrair_chamadas(texto)


def responder_com_ferramentas(
    corpo: list[dict[str, str]],
    modelo: str,
    timeout: float,
    *,
    enviar: Enviar,
    url: str,
    max_passos: int = 5,
) -> tuple[str | None, bool]:
    mensagens_agente: list[dict[str, Any]] = [dict(item) for item in corpo]
    if mensagens_agente and mensagens_agente[0].get("role") == "system":
        mensagens_agente[0]["content"] += "\n\n" + ferramentas.INSTRUCAO_AGENTE
    payload = _payload(modelo, mensagens_agente)
    respondeu = False
    ja_usou_ferramenta = False
    pediu_json = False
    for _passo in range(max_passos):
        dados = enviar(url, payload, timeout)
        if dados is None:
            return None, respondeu
        respondeu = True
        mensagem = dados.get("message") or {}
        chamadas = _chamadas_da_mensagem(mensagem)
        texto = str(mensagem.get("content", "")).strip()
        if not chamadas:
            json_falado = plano_ferramenta.extrair_resposta(texto)
            if json_falado:
                return json_falado, True
            if (
                not ja_usou_ferramenta
                and not pediu_json
                and texto
                and plano_ferramenta.parece_recusa_sem_inspecao(texto)
            ):
                pediu_json = True
                mensagens_agente.append(mensagem)
                mensagens_agente.append({"role": "user", "content": ferramentas.INSTRUCAO_JSON})
                payload["messages"] = mensagens_agente
                continue
            return (texto or None), True
        if mensagem.get("tool_calls"):
            mensagens_agente.append(mensagem)
        else:
            mensagens_agente.append({"role": "assistant", "content": texto, "tool_calls": chamadas})
        _executar_chamadas(mensagens_agente, chamadas)
        ja_usou_ferramenta = True
        payload["messages"] = mensagens_agente
    return "A tarefa excedeu o limite de etapas, senhor.", True


def tentar_modelos(
    corpo: list[dict[str, str]],
    principal: str,
    leve: str,
    cfg: dict[str, str | int | float | bool],
    timeout_jarvis: float,
    *,
    responder: Callable[..., tuple[str | None, bool]],
    limpar: Callable[[str], str],
) -> tuple[str | None, str, str, bool] | None:
    ordem = [(principal, timeout_jarvis, False)]
    if leve != principal:
        ordem.append((leve, float(cfg["segundos_modelo_leve"]), True))
    algum_respondeu = False
    for modelo, timeout, caiu in ordem:
        texto_agente, agente_respondeu = responder(corpo, modelo, timeout)
        if texto_agente:
            return limpar(texto_agente), "", f"{modelo} + ferramentas", caiu
        if agente_respondeu:
            algum_respondeu = True
            break
    if algum_respondeu:
        return (
            None,
            "Não consegui concluir a tarefa com as ferramentas locais, senhor.",
            principal,
            False,
        )
    return None
