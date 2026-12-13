"""Testes da troca de modelo quando a transcrição demora."""

import numpy as np

from voice import ouvir


def test_mantem_o_modelo_quando_a_frase_e_curta(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    escolhido = escuta.modelo
    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(
        escuta,
        "_texto",
        lambda modelo, audio, taxa, vad_filter=True: "bom dia",
    )

    assert escuta.transcrever(np.zeros(160, dtype=np.float32)) == "bom dia"
    assert escuta.modelo == escolhido


def test_para_apos_silencio_depois_de_falar() -> None:
    assert ouvir.deve_parar_gravacao(
        total_segundos=4.0,
        comecou_falar=True,
        silencio_segundos=1.6,
        max_segundos=28.0,
        silencio_limite=1.5,
    )


def test_nao_para_no_meio_da_frase() -> None:
    assert not ouvir.deve_parar_gravacao(
        total_segundos=3.0,
        comecou_falar=True,
        silencio_segundos=0.3,
        max_segundos=28.0,
        silencio_limite=1.5,
    )


def test_reamostrar_encolhe_quando_a_taxa_cai() -> None:
    audio = np.linspace(-1.0, 1.0, num=480, dtype=np.float32)
    saida = ouvir._reamostrar(audio, 48000, 16000)
    assert saida.dtype == np.float32
    assert saida.size == 160


def test_volume_baixo_sobe_e_silencio_fica() -> None:
    fraco = np.full(100, 0.02, dtype=np.float32)
    assert float(np.max(ouvir._ajustar_volume(fraco))) > 0.1
    mudo = np.zeros(100, dtype=np.float32)
    assert float(np.max(ouvir._ajustar_volume(mudo))) == 0.0


def test_aparelho_whisper_devolve_par() -> None:
    aparelho, precisao = ouvir._aparelho_whisper()
    assert aparelho in {"cuda", "cpu"}
    assert precisao in {"float16", "int8"}


def test_nao_piora_o_modelo_quando_demora(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    escolhido = escuta.modelo
    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(
        escuta,
        "_texto",
        lambda modelo, audio, taxa, vad_filter=True: "frase longa",
    )

    assert escuta.transcrever(np.zeros(160, dtype=np.float32)) == "frase longa"
    assert escuta.modelo == escolhido
