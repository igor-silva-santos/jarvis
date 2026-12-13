"""Testes da regra de frase curta, sem falar com o Ollama."""

import importlib.util
from pathlib import Path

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
