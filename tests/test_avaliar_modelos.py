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
