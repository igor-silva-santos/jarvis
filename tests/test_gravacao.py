"""Testes da captura de áudio, sem microfone real."""

import numpy as np
import pytest

from voice import gravacao


def test_energia_e_nivel_de_silencio() -> None:
    mudo = np.zeros(32, dtype=np.float32)
    assert gravacao.energia(mudo) == 0.0
    assert gravacao.nivel(mudo) == 0.0


def test_aparar_silencio_corta_as_pontas() -> None:
    audio = np.concatenate(
        [
            np.zeros(1600, dtype=np.float32),
            np.full(800, 0.2, dtype=np.float32),
            np.zeros(1600, dtype=np.float32),
        ]
    )
    aparado = gravacao.aparar_silencio(audio, taxa=16000, limiar=0.05, margem_s=0.01)
    assert aparado.size < audio.size
    assert float(np.max(np.abs(aparado))) == pytest.approx(0.2)


def test_aparar_silencio_vazio_ou_mudo() -> None:
    assert gravacao.aparar_silencio(np.zeros(0, dtype=np.float32)).size == 0
    mudo = np.zeros(100, dtype=np.float32)
    assert gravacao.aparar_silencio(mudo).size == 100


def test_aparar_nao_apaga_tom_no_meio() -> None:
    audio = np.zeros(16000, dtype=np.float32)
    audio[2000:2400] = 0.05
    audio[7000:7800] = 0.35
    audio[12000:12300] = 0.05
    aparado = gravacao.aparar_silencio(audio, taxa=16000, limiar=0.04, margem_s=0.05)
    assert float(np.max(np.abs(aparado))) == pytest.approx(0.35)
    assert aparado.size > 800
    meio = aparado.size // 2
    assert float(np.max(np.abs(aparado[max(0, meio - 400) : meio + 400]))) == pytest.approx(0.35)


def test_fragmento_curto_espera_antes_de_parar() -> None:
    assert not gravacao.deve_parar_gravacao(
        total_segundos=1.4,
        comecou_falar=True,
        silencio_segundos=1.0,
        max_segundos=28.0,
        silencio_limite=1.7,
        desde_fala=1.4,
        fala_segundos=0.4,
        minimo_fala=0.85,
    )
    assert gravacao.deve_parar_gravacao(
        total_segundos=3.2,
        comecou_falar=True,
        silencio_segundos=2.7,
        max_segundos=28.0,
        silencio_limite=1.7,
        desde_fala=3.2,
        fala_segundos=0.4,
        minimo_fala=0.85,
    )


def test_realcar_fala_nao_mexe_em_silencio_nem_em_pico_alto() -> None:
    mudo = np.zeros(32, dtype=np.float32)
    assert float(np.max(gravacao.realcar_fala(mudo))) == 0.0
    alto = np.full(32, 0.9, dtype=np.float32)
    assert np.array_equal(gravacao.realcar_fala(alto), alto)


def test_preparar_para_whisper_completa_clipe_curto() -> None:
    curto = np.full(800, 0.2, dtype=np.float32)
    pronto = gravacao.preparar_para_whisper(curto, taxa=16000)
    assert pronto.size >= int(1.2 * 16000)
    assert float(np.max(np.abs(pronto))) == pytest.approx(0.2)
