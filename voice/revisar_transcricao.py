"""Revisão rápida da frase no Ollama leve (só quando a transcrição parece errada)."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

from voice.config_cerebro import carregar
from voice.corrigir_transcricao import _normalizar

OLLAMA_GENERATE = "http://127.0.0.1:11434/api/generate"
_TIMEOUT = 12.0


def precisa_revisao_llm(texto: str) -> bool:
    cfg = carregar()
    if not cfg.get("revisar_transcricao", True):
        return False
    norm = _normalizar(texto)
    if len(norm.split()) < 4:
        return False
    sinais = (
        "moa" in norm,
        "procuram" in norm and "quem" in norm,
        "republ" in norm and "proclam" not in norm and "quem" in norm,
        bool(re.search(r"\b\w{1,2}\s+repub", norm)),
    )
    return any(sinais)


def corrigir_com_ollama(texto: str) -> str:
    cfg = carregar()
    modelo = str(cfg.get("modelo_leve", "qwen3.5:2b"))
    prompt = (
        "Você corrige frases ditadas em português do Brasil com erros de reconhecimento de voz. "
        "Responda APENAS com a frase corrigida, sem aspas, sem explicação.\n"
        f"Entrada: {texto.strip()}\n"
        "Corrigida:"
    )
    payload = {
        "model": modelo,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {"num_predict": 80, "temperature": 0.1},
    }
    dados = _enviar(payload)
    if not dados:
        return texto
    saida = str(dados.get("response", "")).strip()
    saida = re.sub(r"^(corrigida|saída|resposta)\s*:\s*", "", saida, flags=re.I).strip()
    if not saida or len(saida) < 4:
        return texto
    return saida.split("\n")[0].strip()


def _enviar(payload: dict) -> dict | None:
    corpo = json.dumps(payload).encode("utf-8")
    pedido = urllib.request.Request(
        OLLAMA_GENERATE,
        data=corpo,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=_TIMEOUT) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, TimeoutError, json.JSONDecodeError):
        return None
