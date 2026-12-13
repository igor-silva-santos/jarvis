"""Mede modelos locais no Ollama, um por vez, só no processador."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from pathlib import Path

OLLAMA = "http://127.0.0.1:11434"
LIMITE_SEGUNDOS = 15
MODELOS = ("qwen3.5:2b", "qwen3.5:4b", "gemma4:e2b")
PASTA_SAIDA = Path(__file__).resolve().parent.parent / "tests" / "saida-modelos"

PROMPTS = (
    "Responda em uma frase curta, em português do Brasil, tratando o usuário por senhor: bom dia.",
    "Resuma em duas frases, em português, estes e-mails fictícios: "
    "a conta de luz vence amanhã; a reunião foi cancelada; a entrega chega sexta.",
    "Classifique em JSON, com as chaves importante, ignorar ou fatura, estes itens fictícios: "
    "boleto do condomínio, propaganda de loja, convite de reunião amanhã.",
    "Leia em voz alta, por extenso, a data 22/10/2026 e o valor R$ 1.250,00.",
    "Responda em uma frase falada, em português, tratando o usuário por senhor: "
    "o que merece atenção hoje se a conta vence amanhã?",
)


def corpo(modelo: str, prompt: str) -> bytes:
    return json.dumps(
        {
            "model": modelo,
            "prompt": prompt,
            "stream": False,
            "keep_alive": 0,
            "think": False,
            "options": {"num_gpu": 0, "num_predict": 80, "temperature": 0.2},
        }
    ).encode()


def gerar(modelo: str, prompt: str, limite: int = 45) -> dict:
    pedido = urllib.request.Request(
        f"{OLLAMA}/api/generate",
        data=corpo(modelo, prompt),
        headers={"Content-Type": "application/json"},
    )
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(pedido, timeout=limite) as resposta:
            dado = json.loads(resposta.read().decode())
    except (TimeoutError, urllib.error.URLError) as erro:
        return {"modelo": modelo, "erro": str(erro), "segundos": time.perf_counter() - inicio}
    duracao = time.perf_counter() - inicio
    avaliados = int(dado.get("eval_count") or 0)
    nanos = int(dado.get("eval_duration") or 0)
    tokens_por_segundo = (avaliados / (nanos / 1e9)) if nanos else 0.0
    return {
        "modelo": modelo,
        "segundos": round(duracao, 2),
        "tokens": avaliados,
        "tokens_por_segundo": round(tokens_por_segundo, 2),
        "texto": (dado.get("response") or "").strip(),
    }


def cabe_na_frase_curta(resultado: dict) -> bool:
    if resultado.get("erro"):
        return False
    return float(resultado.get("segundos") or 999) <= LIMITE_SEGUNDOS and bool(
        resultado.get("texto")
    )


def medir(
    modelos: Sequence[str],
    prompts: Sequence[str],
    funcao_gerar: Callable[[str, str], dict] = gerar,
) -> list[dict]:
    resultados: list[dict] = []
    for modelo in modelos:
        for indice, prompt in enumerate(prompts, start=1):
            print(f"Medindo {modelo}, prompt {indice}/{len(prompts)}...", flush=True)
            resultado = funcao_gerar(modelo, prompt)
            resultado["prompt"] = indice
            resultados.append(resultado)
            print(json.dumps(resultado, ensure_ascii=False), flush=True)
    return resultados


def main() -> int:
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    destino = PASTA_SAIDA / "medicao.json"
    resultados = medir(MODELOS, PROMPTS)
    destino.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Salvo em {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
