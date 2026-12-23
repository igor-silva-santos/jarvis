"""Conversa com o OpenJarvis ou Ollama local (sem enviar áudio)."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from datetime import datetime
from typing import Any

from voice import agente_ferramentas, nuvem
from voice.config_cerebro import carregar
from voice.persona import instrucao_sistema

OPENJARVIS = "http://127.0.0.1:8000/v1/chat/completions"
OPENJARVIS_HEALTH = "http://127.0.0.1:8000/health"
OLLAMA_OPENAI = "http://127.0.0.1:11434/v1/chat/completions"
OLLAMA_CHAT = "http://127.0.0.1:11434/api/chat"
OLLAMA_GENERATE = "http://127.0.0.1:11434/api/generate"
MAX_TROCAS = 6
_sessao_modelo: str | None = None


def _agora_local() -> datetime:
    return datetime.now().astimezone()


def _agora_texto() -> str:
    return _agora_local().strftime("%H:%M do dia %d/%m/%Y")


def _data_texto() -> str:
    return _agora_local().strftime("%d/%m/%Y")


def _pergunta_sobre_hora(texto: str) -> bool:
    norm = re.sub(r"[^\w\s]", " ", texto.lower())
    return bool(re.search(r"\b(hora|horas|horario|relógio|relogio)\b", norm))


def _pergunta_sobre_data(texto: str) -> bool:
    norm = re.sub(r"[^\w\s]", " ", texto.lower())
    return bool(re.search(r"\b(que dia|qual dia|data de hoje|dia de hoje|que data)\b", norm))


def _pergunta_mista(texto: str) -> bool:
    baixo = texto.lower()
    tem_clima = bool(re.search(r"\b(clima|previs[aã]o|tempo)\b", baixo))
    return (_pergunta_sobre_hora(texto) and _pergunta_sobre_data(texto)) or (
        tem_clima and (_pergunta_sobre_hora(texto) or _pergunta_sobre_data(texto))
    )


def _instrucao_sistema() -> str:
    return instrucao_sistema(_agora_texto())


def _limpar_para_fala(texto: str) -> str:
    limpo = texto.strip()
    limpo = re.sub(r"\*+", "", limpo)
    limpo = re.sub(r"^[-•]\s+", "", limpo, flags=re.MULTILINE)
    limpo = re.sub(r"\s+", " ", limpo)
    limpo = re.sub(r"\bÀ suas\b", "Às suas", limpo)
    limpo = re.sub(r"\bà suas\b", "às suas", limpo)
    return limpo.strip()


def mensagens(historico: list[dict[str, str]], pergunta: str) -> list[dict[str, str]]:
    pergunta_final = pergunta
    so_data = _pergunta_sobre_data(pergunta) and not _pergunta_mista(pergunta)
    so_hora = _pergunta_sobre_hora(pergunta) and not _pergunta_mista(pergunta)
    if so_data:
        pergunta_final = (
            f"{pergunta}\n"
            f"(Data de hoje no Windows: {_data_texto()}. "
            "Responda só a data em português falado, sem inventar.)"
        )
    elif so_hora:
        pergunta_final = (
            f"{pergunta}\n"
            f"(Use exatamente este horário do Windows: {_agora_texto()}. "
            "Diga o horário em português falado, em uma frase curta.)"
        )
    return [
        {"role": "system", "content": _instrucao_sistema()},
        *historico,
        {"role": "user", "content": pergunta_final},
    ]


def anexar_troca(
    historico: list[dict[str, str]], pergunta: str, resposta: str
) -> list[dict[str, str]]:
    novo = [
        *historico,
        {"role": "user", "content": pergunta},
        {"role": "assistant", "content": resposta},
    ]
    return novo[-(MAX_TROCAS * 2) :]


def aquecer_modelo() -> tuple[bool, str]:
    """Carrega o modelo principal; se falhar, tenta o leve."""
    global _sessao_modelo
    cfg = carregar()
    principal = str(cfg["modelo"])
    leve = str(cfg["modelo_leve"])
    limite = int(cfg["segundos_antes_leve"])
    if _aquecer_um(principal, limite):
        _sessao_modelo = principal
        return True, principal
    if _aquecer_um(leve, int(cfg["segundos_modelo_leve"])):
        _sessao_modelo = leve
        return True, leve
    _sessao_modelo = None
    return False, principal


def _preferir_openjarvis(cfg: dict[str, str | int | float | bool]) -> bool:
    valor = cfg.get("preferir_openjarvis", True)
    if isinstance(valor, bool):
        return valor
    return str(valor).lower() in {"1", "true", "sim", "yes"}


def _tentar_openjarvis(
    corpo: list[dict[str, str]],
    modelo: str,
    timeout: float,
) -> str | None:
    if not _servico_ok(OPENJARVIS_HEALTH):
        return None
    texto = _postar_openai(OPENJARVIS, corpo, modelo, timeout)
    if not texto:
        return None
    return _limpar_para_fala(texto)


def responder(
    pergunta: str,
    historico: list[dict[str, str]],
) -> tuple[str | None, str, str, bool]:
    """Devolve (texto, diagnóstico, modelo_usado, caiu_no_leve)."""
    cfg = carregar()
    corpo = mensagens(historico, pergunta)
    principal = str(cfg["modelo"])
    leve = str(cfg["modelo_leve"])
    timeout_jarvis = float(cfg.get("segundos_openjarvis", 25))

    if nuvem.ativa(cfg):
        texto_nuvem, nome_nuvem = nuvem.responder(corpo, cfg)
        if texto_nuvem:
            return _limpar_para_fala(texto_nuvem), "", nome_nuvem, False

    ollama_no_ar = _servico_ok("http://127.0.0.1:11434/api/tags")
    if ollama_no_ar:
        agente = agente_ferramentas.tentar_modelos(
            corpo,
            principal,
            leve,
            cfg,
            timeout_jarvis,
            responder=_responder_com_ferramentas,
            limpar=_limpar_para_fala,
        )
        if agente is not None:
            return agente

    if _preferir_openjarvis(cfg):
        texto = _tentar_openjarvis(corpo, principal, timeout_jarvis)
        if texto:
            return texto, "", "openjarvis", False

    if _sessao_modelo == leve:
        texto = _tentar_modelo(corpo, leve, float(cfg["segundos_modelo_leve"]))
        if texto:
            return _limpar_para_fala(texto), "", leve, False
    elif _sessao_modelo == principal:
        texto = _tentar_modelo(corpo, principal, float(cfg["segundos_antes_leve"]))
        if texto:
            return _limpar_para_fala(texto), "", principal, False
    else:
        texto = _tentar_modelo(corpo, principal, float(cfg["segundos_antes_leve"]))
        if texto:
            return _limpar_para_fala(texto), "", principal, False
        texto = _tentar_modelo(corpo, leve, float(cfg["segundos_modelo_leve"]))
        if texto:
            return _limpar_para_fala(texto), "", leve, True
    if ollama_no_ar:
        return (
            None,
            "O Ollama está no ar, mas os dois modelos demoraram demais. "
            "Feche programas pesados ou use Pausar casa antes de jogar.",
            leve,
            True,
        )
    return (
        None,
        "O Ollama não respondeu, mesmo após a tentativa de inicialização automática.",
        principal,
        False,
    )


def _responder_com_ferramentas(
    corpo: list[dict[str, str]], modelo: str, timeout: float, *, max_passos: int = 5
) -> tuple[str | None, bool]:
    """Deixa o modelo escolher ferramentas, executar em ciclos e ler os resultados."""
    return agente_ferramentas.responder_com_ferramentas(
        corpo,
        modelo,
        timeout,
        enviar=_enviar_json,
        url=OLLAMA_CHAT,
        max_passos=max_passos,
    )


def _tentar_modelo(mensagens: list[dict[str, str]], modelo: str, timeout: float) -> str | None:
    for funcao in (_postar_ollama_generate, _postar_ollama_chat, _postar_openai_compat):
        texto = funcao(mensagens, modelo, timeout)
        if texto:
            return texto
    return None


def _aquecer_um(modelo: str, timeout: float) -> bool:
    payload = {
        "model": modelo,
        "prompt": "Responda só: pronto.",
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {"num_predict": 6, "temperature": 0},
    }
    return _enviar_json(OLLAMA_GENERATE, payload, timeout) is not None


def _payload(mensagens: list[dict[str, str]], modelo: str) -> dict[str, Any]:
    return {
        "model": modelo,
        "messages": mensagens,
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {
            "num_predict": 100 if "2b" in modelo else 120,
            "temperature": 0.3,
        },
    }


def _prompt_de_mensagens(mensagens: list[dict[str, str]]) -> str:
    linhas: list[str] = []
    for item in mensagens:
        papel = item["role"]
        texto = item["content"]
        if papel == "system":
            linhas.append(f"Instruções: {texto}")
        elif papel == "user":
            linhas.append(f"Usuário: {texto}")
        else:
            linhas.append(f"Assistente: {texto}")
    linhas.append("Assistente:")
    return "\n".join(linhas)


def _postar_ollama_generate(
    mensagens: list[dict[str, str]], modelo: str, timeout: float
) -> str | None:
    payload = {
        "model": modelo,
        "prompt": _prompt_de_mensagens(mensagens),
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {
            "num_predict": 100 if "2b" in modelo else 120,
            "temperature": 0.3,
        },
    }
    dados = _enviar_json(OLLAMA_GENERATE, payload, timeout)
    if dados is None:
        return None
    texto = str(dados.get("response", "")).strip()
    return texto or None


def _postar_ollama_chat(mensagens: list[dict[str, str]], modelo: str, timeout: float) -> str | None:
    dados = _enviar_json(OLLAMA_CHAT, _payload(mensagens, modelo), timeout)
    if dados is None:
        return None
    mensagem = dados.get("message") or {}
    texto = str(mensagem.get("content", "")).strip()
    return texto or None


def _postar_openai_compat(
    mensagens: list[dict[str, str]], modelo: str, timeout: float
) -> str | None:
    return _postar_openai(OLLAMA_OPENAI, mensagens, modelo, timeout)


def _postar_openai(
    url: str, mensagens: list[dict[str, str]], modelo: str, timeout: float
) -> str | None:
    dados = _enviar_json(url, _payload(mensagens, modelo), timeout)
    if dados is None:
        return None
    return _extrair_openai(dados)


def _enviar_json(url: str, payload: dict[str, Any], timeout: float) -> dict[str, Any] | None:
    corpo = json.dumps(payload).encode("utf-8")
    pedido = urllib.request.Request(
        url,
        data=corpo,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, TimeoutError, json.JSONDecodeError):
        return None


def _extrair_openai(dados: dict[str, Any]) -> str | None:
    escolhas = dados.get("choices") or []
    if not escolhas:
        return None
    mensagem = escolhas[0].get("message") or {}
    texto = str(mensagem.get("content", "")).strip()
    return texto or None


def _servico_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=0.6) as resposta:
            return resposta.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False
