"""Testes da regra de frase curta, sem falar com o Ollama."""

import importlib.util
import json
import urllib.error
from pathlib import Path
from unittest.mock import patch

_CAMINHO = Path(__file__).resolve().parents[1] / "scripts" / "avaliar-modelos.py"
_ESPECIFICACAO = importlib.util.spec_from_file_location("avaliar_modelos", _CAMINHO)
_MODULO = importlib.util.module_from_spec(_ESPECIFICACAO)
_ESPECIFICACAO.loader.exec_module(_MODULO)


def test_frase_curta_dentro_do_limite_passa() -> None:
    assert _MODULO.cabe_na_frase_curta({"segundos": 9.5, "texto": "Bom dia, senhor."})


def test_frase_lenta_nao_passa() -> None:
    assert _MODULO.cabe_na_frase_curta({"segundos": 16, "texto": "Bom dia."}) is False


def test_erro_nao_passa() -> None:
    assert _MODULO.cabe_na_frase_curta({"erro": "timeout", "segundos": 40}) is False


def test_corpo_monta_o_pedido() -> None:
    dado = json.loads(_MODULO.corpo("qwen3.5:2b", "oi"))
    assert dado["model"] == "qwen3.5:2b"
    assert dado["prompt"] == "oi"
    assert dado["stream"] is False
    assert dado["keep_alive"] == 0
    assert dado["think"] is False
    assert dado["options"] == {"num_predict": 80, "temperature": 0.2}


def test_gerar_calcula_tokens_por_segundo() -> None:
    class Resposta:
        def read(self) -> bytes:
            return b'{"eval_count": 10, "eval_duration": 2000000000, "response": " Bom dia. "}'

        def __enter__(self):
            return self

        def __exit__(self, *args) -> bool:
            return False

    with patch("urllib.request.urlopen", return_value=Resposta()):
        resultado = _MODULO.gerar("m", "p")
    assert resultado["modelo"] == "m"
    assert resultado["tokens"] == 10
    assert resultado["tokens_por_segundo"] == 5.0
    assert resultado["texto"] == "Bom dia."
    assert resultado["segundos"] >= 0


def test_gerar_registra_erro_de_rede() -> None:
    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("fora do ar")):
        resultado = _MODULO.gerar("m", "p")
    assert resultado["modelo"] == "m"
    assert "fora do ar" in resultado["erro"]


def test_main_salva_o_json(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(_MODULO, "PASTA_SAIDA", tmp_path)
    monkeypatch.setattr(_MODULO, "medir", lambda modelos, prompts: [{"modelo": "x", "prompt": 1}])
    assert _MODULO.main() == 0
    salvo = json.loads((tmp_path / "medicao.json").read_text(encoding="utf-8"))
    assert salvo == [{"modelo": "x", "prompt": 1}]


def test_medir_cobre_todos_os_modelos_e_prompts() -> None:
    chamadas: list[tuple[str, str]] = []

    def falsa(modelo: str, prompt: str) -> dict:
        chamadas.append((modelo, prompt))
        return {"modelo": modelo, "segundos": 1.0, "texto": "ok"}

    resultados = _MODULO.medir(["a:1b", "b:2b"], ["p1", "p2", "p3"], funcao_gerar=falsa)

    assert len(resultados) == 6
    assert chamadas == [
        ("a:1b", "p1"),
        ("a:1b", "p2"),
        ("a:1b", "p3"),
        ("b:2b", "p1"),
        ("b:2b", "p2"),
        ("b:2b", "p3"),
    ]
    assert [resultado["prompt"] for resultado in resultados] == [1, 2, 3, 1, 2, 3]


def test_medir_preserva_erros() -> None:
    def falha(modelo: str, prompt: str) -> dict:
        return {"modelo": modelo, "erro": "timeout"}

    resultados = _MODULO.medir(["a:1b"], ["p1"], funcao_gerar=falha)

    assert resultados[0]["erro"] == "timeout"
    assert resultados[0]["prompt"] == 1
