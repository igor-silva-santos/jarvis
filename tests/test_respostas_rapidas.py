"""Testes de hora e data sem Ollama."""

import sys
import types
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


def test_hora_reconhece_e_data_tem_prioridade() -> None:
    assert respostas_rapidas.pergunta_sobre_hora("que horas são?")
    assert not respostas_rapidas.pergunta_sobre_hora("que dia é hoje")


def test_por_extenso_cai_no_numero_sem_a_biblioteca(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "num2words", None)
    assert respostas_rapidas._por_extenso(12) == "12"


def test_frase_hora_em_ponto_e_com_minutos(monkeypatch) -> None:
    fixo = datetime(2026, 10, 22, 15, 0, tzinfo=timezone(timedelta(hours=-3)))
    monkeypatch.setattr(respostas_rapidas, "_agora_local", lambda: fixo)
    assert "em ponto" in respostas_rapidas.frase_hora()
    com_minutos = fixo.replace(minute=9)
    monkeypatch.setattr(respostas_rapidas, "_agora_local", lambda: com_minutos)
    assert " e " in respostas_rapidas.frase_hora()


def test_por_extenso_usa_a_biblioteca_quando_existe(monkeypatch) -> None:
    modulo = types.SimpleNamespace(num2words=lambda valor, lang: f"{valor} ({lang})")
    monkeypatch.setitem(sys.modules, "num2words", modulo)
    assert respostas_rapidas._por_extenso(12) == "12 (pt_BR)"


def test_resposta_direta_de_data(monkeypatch) -> None:
    fixo = datetime(2026, 10, 22, 15, 9, tzinfo=timezone(timedelta(hours=-3)))
    monkeypatch.setattr(respostas_rapidas, "_agora_local", lambda: fixo)
    assert respostas_rapidas.resposta_direta("que dia é hoje") == respostas_rapidas.frase_data()


def test_resposta_direta_hora_e_none(monkeypatch) -> None:
    fixo = datetime(2026, 10, 22, 15, 9, tzinfo=timezone(timedelta(hours=-3)))
    monkeypatch.setattr(respostas_rapidas, "_agora_local", lambda: fixo)
    assert respostas_rapidas.resposta_direta("que horas são") == respostas_rapidas.frase_hora()
    assert respostas_rapidas.resposta_direta("explique buracos negros") is None
