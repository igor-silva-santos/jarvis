"""Fala alta não pode terminar em transcrição vazia."""

import numpy as np
import pytest

from voice import ouvir
from voice.gravacao import aparar_silencio


def test_aparar_nao_reduz_fala_alta_a_um_clique() -> None:
    audio = np.zeros(16000, dtype=np.float32)
    audio[100] = 0.25
    aparado = aparar_silencio(audio, taxa=16000, limiar=0.05, margem_s=0.01)
    assert aparado.size == audio.size


def test_fala_alta_tenta_de_novo_quando_vad_vem_vazio(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    chamadas: list[tuple[bool, bool]] = []

    def falso_texto(modelo, audio, taxa, *, vad_filter, filtrar_silencio=True, **_k):
        chamadas.append((vad_filter, filtrar_silencio))
        if vad_filter or filtrar_silencio:
            return ""
        return "que horas sao"

    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(escuta, "_texto", falso_texto)
    audio = np.full(1600, 0.25, dtype=np.float32)
    assert escuta.transcrever(audio) == "que horas sao"
    assert (False, False) in chamadas


def test_fala_alta_vazia_depois_do_retry_nao_inventa(monkeypatch, tmp_path) -> None:
    escuta = ouvir.Escuta()
    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(
        escuta,
        "_texto",
        lambda modelo, audio, taxa, *, vad_filter, filtrar_silencio=True, **_k: "",
    )
    monkeypatch.setattr(ouvir, "salvar_falha", lambda audio, taxa: tmp_path / "falha-1.wav")
    audio = np.full(1600, 0.25, dtype=np.float32)
    assert escuta.transcrever(audio) == ""


def test_realcar_sobe_fala_com_pico_moderado() -> None:
    from voice.gravacao import realcar_fala

    audio = np.full(1600, 0.25, dtype=np.float32)
    saida = realcar_fala(audio)
    assert float(np.max(saida)) == pytest.approx(0.90)


def test_temperatura_de_reserva_quando_fala_alta_vem_vazia(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    temps: list[object] = []

    def falso_texto(
        modelo, audio, taxa, *, vad_filter, filtrar_silencio=True, temperatura=0.0
    ):
        temps.append(temperatura)
        if temperatura == [0.0, 0.2, 0.4]:
            return "jarvis"
        return ""

    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(escuta, "_texto", falso_texto)
    audio = np.full(1600, 0.25, dtype=np.float32)
    assert escuta.transcrever(audio) == "jarvis"
    assert [0.0, 0.2, 0.4] in temps


def test_cuda_vazia_cai_para_cpu(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    etapas = {"n": 0}

    def falso_vad(audio, taxa):
        etapas["n"] += 1
        return ""

    def falso_texto(modelo, audio, taxa, *, vad_filter, filtrar_silencio=True, **_k):
        if escuta._forcar_cpu:
            return "e ai"
        return ""

    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(escuta, "_transcrever_com_vad", falso_vad)
    monkeypatch.setattr(escuta, "_texto", falso_texto)
    monkeypatch.setattr(ouvir, "_escolher_aparelho", lambda: ("cuda", "int8_float16"))
    audio = np.full(800, 0.2, dtype=np.float32)
    assert escuta.transcrever(audio) == "e ai"
    assert escuta._forcar_cpu is True
