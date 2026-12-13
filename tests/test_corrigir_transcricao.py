"""Correção de transcrições confusas."""

from voice.corrigir_transcricao import aplicar


def test_curacao_vira_que_horas() -> None:
    texto, nota = aplicar("curação")
    assert texto == "que horas são"
    assert nota is not None


def test_moa_republica_e_procuram() -> None:
    texto, nota = aplicar("Quem procuram a Moa República no Brasil?")
    assert "proclamou" in texto.lower()
    assert "moa" not in texto.lower()
    assert nota is not None


def test_frase_normal_nao_muda() -> None:
    texto, nota = aplicar("explique o sistema solar")
    assert texto == "explique o sistema solar"
    assert nota is None
