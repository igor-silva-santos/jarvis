"""Testes da regra de frase curta, sem falar com o Ollama."""

from importlib.machinery import SourceFileLoader
from pathlib import Path

_MODULO = SourceFileLoader(
    "avaliar_modelos",
    str(Path(__file__).resolve().parents[1] / "scripts" / "avaliar-modelos.py"),
).load_module()


def test_frase_curta_dentro_do_limite_passa() -> None:
    assert _MODULO.cabe_na_frase_curta({"segundos": 9.5, "texto": "Bom dia, senhor."})


def test_frase_lenta_nao_passa() -> None:
    assert _MODULO.cabe_na_frase_curta({"segundos": 16, "texto": "Bom dia."}) is False


def test_erro_nao_passa() -> None:
    assert _MODULO.cabe_na_frase_curta({"erro": "timeout", "segundos": 40}) is False
