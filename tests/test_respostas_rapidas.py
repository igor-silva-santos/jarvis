"""Testes de hora e data sem Ollama."""

from datetime import datetime, timedelta, timezone

from voice import respostas_rapidas


def test_pesquisa_web_avisa_limite() -> None:
    frase = respostas_rapidas.resposta_direta("pesquise na internet sobre lua")
    assert frase is not None
    assert "internet" in frase.lower()


def test_data_reconhece_variacoes() -> None:
    assert respostas_rapidas.pergunta_sobre_data("Como é a data de hoje?")
    assert respostas_rapidas.pergunta_sobre_data("Que dia hoje?")


def test_frase_data_com_ano_correto(monkeypatch) -> None:
    fixo = datetime(2026, 10, 22, 15, 9, tzinfo=timezone(timedelta(hours=-3)))
    monkeypatch.setattr(respostas_rapidas, "_agora_local", lambda: fixo)
    frase = respostas_rapidas.frase_data()
    assert "2026" in frase or "dois mil e vinte e seis" in frase
    assert "outubro" in frase
