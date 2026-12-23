"""Esquemas das ferramentas que o agente pode escolher."""

from __future__ import annotations

from typing import Any

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "find_application",
            "description": (
                "Procure programas instalados neste computador cujo nome se pareça "
                "com o pedido. Use antes de abrir se o nome falado for vago."
            ),
            "parameters": {
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": {"type": "string", "description": "Nome falado do programa"}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_application",
            "description": (
                "Abra um aplicativo instalado ou um site. Aceita o nome falado, "
                "como 'programa da Epic Games' ou 'chrome'."
            ),
            "parameters": {
                "type": "object",
                "required": ["target"],
                "properties": {
                    "target": {"type": "string", "description": "Nome do aplicativo ou site"}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_open_programs",
            "description": (
                "Liste as janelas e programas visíveis agora neste computador "
                "e informe quantos estão abertos."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Abra uma pesquisa na web sobre o assunto pedido pelo senhor.",
            "parameters": {
                "type": "object",
                "required": ["query"],
                "properties": {"query": {"type": "string", "description": "Termos da pesquisa"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_media",
            "description": "Controle a mídia ativa no Windows.",
            "parameters": {
                "type": "object",
                "required": ["action"],
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["next", "previous", "play_pause"],
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_media",
            "description": "Identifique a faixa que está tocando ou pausada no Windows.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Consulte o clima atual e a previsão de hoje para uma cidade.",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "Nome da cidade"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_clock",
            "description": "Leia a data ou hora local do computador, somente quando solicitado.",
            "parameters": {
                "type": "object",
                "required": ["kind"],
                "properties": {"kind": {"type": "string", "enum": ["time", "date"]}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_home",
            "description": (
                "Consulte ou controle um dispositivo da casa pelo Home Assistant. "
                "Ações críticas pedem confirmação do senhor."
            ),
            "parameters": {
                "type": "object",
                "required": ["request"],
                "properties": {
                    "request": {"type": "string", "description": "Pedido do senhor para a casa"}
                },
            },
        },
    },
]

INSTRUCAO_AGENTE = (
    "Você é um agente pessoal com ferramentas neste computador. "
    "Para inspecionar o PC ou executar uma ação, escolha uma ferramenta e aguarde o resultado. "
    "Pode usar mais de uma ferramenta na mesma tarefa. "
    "Nunca diga que abriu um programa, leu o clima, viu janelas ou mexeu na casa "
    "sem receber confirmação da ferramenta. "
    "Se o senhor pedir algo do computador, inspecione com ferramenta em vez de recusar. "
    "Não use o relógio ou a data como resposta quando isso não tiver sido pedido. "
    "A casa vem por último e ações críticas exigem confirmação. "
    "Se o tool calling nativo falhar, responda só com JSON "
    '{"ferramenta":"nome","argumentos":{...}} ou {"resposta":"frase falada"}. '
    "Responda em português do Brasil, de forma breve e natural."
)

INSTRUCAO_JSON = (
    "O pedido exige inspecionar ou agir neste computador. "
    "Responda somente com JSON: "
    '{"ferramenta":"nome","argumentos":{...}} '
    "usando uma ferramenta da lista. Não recuse sem tentar."
)
