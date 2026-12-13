"""Revisão de transcrição suspeita."""

from voice import revisar_transcricao


def test_precisa_revisao_detecta_moa() -> None:
    assert revisar_transcricao.precisa_revisao_llm("Quem procuram a Moa no Brasil")


def test_precisa_revisao_ignora_ola() -> None:
    assert not revisar_transcricao.precisa_revisao_llm("bom dia senhor")
