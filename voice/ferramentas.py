"""Ferramentas que o agente JARVIS pode escolher durante uma conversa."""

from __future__ import annotations

import json
from typing import Any

from voice import (
    casa_fala,
    catalogo_ferramentas,
    clima,
    controle_pc,
    midia_windows,
    programas_abertos,
    respostas_rapidas,
)
from voice.alvo_programa import listar_parecidos

TOOLS = catalogo_ferramentas.TOOLS
INSTRUCAO_AGENTE = catalogo_ferramentas.INSTRUCAO_AGENTE
INSTRUCAO_JSON = catalogo_ferramentas.INSTRUCAO_JSON


def executar(nome: str, argumentos: dict[str, Any]) -> str:
    """Executa uma ferramenta permitida e devolve um resultado curto ao agente."""
    try:
        if nome == "find_application":
            consulta = _texto(argumentos, "query")
            parecidos = listar_parecidos(consulta)
            if not parecidos:
                return f"Não encontrei programa parecido com {consulta} neste computador."
            return "Programas parecidos: " + ", ".join(parecidos) + "."
        if nome == "open_application":
            resultado = controle_pc.abrir_aplicativo(_texto(argumentos, "target"))
        elif nome == "list_open_programs":
            resultado = programas_abertos.frase_programas_abertos()
        elif nome == "search_web":
            resultado = controle_pc.pesquisar(_texto(argumentos, "query"))
        elif nome == "control_media":
            resultado = controle_pc.controlar_midia(_texto(argumentos, "action"))
        elif nome == "get_weather":
            cidade = clima.nome_cidade(str(argumentos.get("city") or "").strip())
            pedido = f"clima em {cidade}" if cidade else "clima"
            resultado = clima.responder(pedido)
        elif nome == "get_current_media":
            resultado = midia_windows.faixa_atual()
        elif nome == "control_home":
            resultado = casa_fala.fala_para_loop(_texto(argumentos, "request"))
        elif nome == "get_clock":
            tipo = _texto(argumentos, "kind")
            if tipo == "time":
                resultado = respostas_rapidas.frase_hora()
            elif tipo == "date":
                resultado = respostas_rapidas.frase_data()
            else:
                return "A ferramenta recebeu um tipo de relógio inválido."
        else:
            return f"Ferramenta indisponível: {nome}."
    except (KeyError, TypeError, ValueError) as erro:
        return f"Argumentos inválidos para {nome}: {erro}."
    return str(resultado or "A ferramenta não retornou confirmação.")


def _texto(argumentos: dict[str, Any], chave: str) -> str:
    valor = argumentos.get(chave)
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"'{chave}' precisa ser um texto não vazio")
    return valor.strip()


def argumentos_tool(valor: object) -> dict[str, Any]:
    if isinstance(valor, dict):
        return valor
    if isinstance(valor, str):
        if not valor.strip():
            return {}
        dados = json.loads(valor)
        if isinstance(dados, dict):
            return dados
    if valor is None:
        return {}
    raise ValueError("argumentos de ferramenta não são um objeto")
