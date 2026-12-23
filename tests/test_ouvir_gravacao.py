"""Testes da gravação de áudio de ouvir.py, com sounddevice falso."""

import sys
import types

import numpy as np
import pytest

from voice import gravacao, ouvir


def test_canais_entrada_limita_a_dois(monkeypatch) -> None:
    info = {"max_input_channels": 5}
    monkeypatch.setitem(
        sys.modules, "sounddevice", types.SimpleNamespace(query_devices=lambda indice: info)
    )
    assert ouvir._canais_entrada(None) == 1
    assert ouvir._canais_entrada(3) == 2
    info["max_input_channels"] = 0
    assert ouvir._canais_entrada(3) == 1


def test_taxa_nativa_usa_a_do_aparelho(monkeypatch) -> None:
    monkeypatch.setitem(
        sys.modules,
        "sounddevice",
        types.SimpleNamespace(query_devices=lambda indice: {"default_samplerate": 44100}),
    )
    assert ouvir._taxa_nativa(None) == ouvir.TAXA
    assert ouvir._taxa_nativa(2) == 44100
    monkeypatch.setitem(
        sys.modules, "sounddevice", types.SimpleNamespace(query_devices=lambda indice: {})
    )
    assert ouvir._taxa_nativa(2) == ouvir.TAXA


def test_gravar_na_taxa_grava_e_vira_mono(monkeypatch) -> None:
    registro = {}

    def rec(amostras, samplerate, channels, dtype, device):
        registro.update(amostras=amostras, samplerate=samplerate, channels=channels, device=device)
        return np.array([[0.5, 0.5], [1.0, 0.0]], dtype=np.float32)

    monkeypatch.setitem(
        sys.modules, "sounddevice", types.SimpleNamespace(rec=rec, wait=lambda: None)
    )
    audio = ouvir._gravar_na_taxa(0.5, 1000, 3, 2)
    assert registro == {"amostras": 500, "samplerate": 1000, "channels": 2, "device": 3}
    assert audio.tolist() == [0.5, 0.5]


def test_gravar_bloco_reamostra_quando_a_taxa_nativa_difere(monkeypatch) -> None:
    class PortAudioError(Exception):
        pass

    chamadas = []

    def gravar_na_taxa(segundos, taxa, entrada, canais):
        chamadas.append(taxa)
        return np.ones(100, dtype=np.float32)

    monkeypatch.setitem(
        sys.modules, "sounddevice", types.SimpleNamespace(PortAudioError=PortAudioError)
    )
    monkeypatch.setattr(gravacao, "_gravar_na_taxa", gravar_na_taxa)
    monkeypatch.setattr(gravacao, "_taxa_nativa", lambda entrada: 8000)
    audio = ouvir._gravar_bloco(0.1, 16000, None, 1)
    assert chamadas == [8000]
    assert audio.size == 200


def test_gravar_bloco_propaga_erro_quando_a_taxa_e_a_nativa(monkeypatch) -> None:
    class PortAudioError(Exception):
        pass

    def gravar_na_taxa(*args):
        raise PortAudioError("falhou")

    monkeypatch.setitem(
        sys.modules, "sounddevice", types.SimpleNamespace(PortAudioError=PortAudioError)
    )
    monkeypatch.setattr(gravacao, "_gravar_na_taxa", gravar_na_taxa)
    monkeypatch.setattr(gravacao, "_taxa_nativa", lambda entrada: 16000)
    with pytest.raises(PortAudioError):
        ouvir._gravar_bloco(0.1, 16000, None, 1)


def test_gravar_aplica_volume_e_mostra_o_microfone(monkeypatch, capsys) -> None:
    monkeypatch.setattr(gravacao, "indice_entrada", lambda: 3)
    monkeypatch.setattr(gravacao, "nome_entrada", lambda indice: "Mic USB")
    monkeypatch.setattr(gravacao, "_canais_entrada", lambda indice: 1)
    monkeypatch.setattr(
        gravacao, "_gravar_bloco", lambda *args: np.full(100, 0.01, dtype=np.float32)
    )
    audio = ouvir.gravar(1.0)
    assert "Microfone [3] Mic USB" in capsys.readouterr().out
    assert float(np.max(audio)) == pytest.approx(0.08)


def _sem_fluxo(monkeypatch) -> None:
    monkeypatch.setattr("voice.captura.abrir_fluxo", lambda *_a, **_k: None)


def test_gravar_ate_silencio_para_depois_da_fala(monkeypatch) -> None:
    blocos = [np.full(1920, 0.5, dtype=np.float32)] * 12 + [np.zeros(1920, dtype=np.float32)] * 40
    fila = iter(blocos)
    gravados: list[np.ndarray] = []

    def gravar_bloco(*args):
        pedaco = next(fila)
        gravados.append(pedaco)
        return pedaco

    _sem_fluxo(monkeypatch)
    monkeypatch.setattr(gravacao, "indice_entrada", lambda: 0)
    monkeypatch.setattr(gravacao, "_canais_entrada", lambda indice: 1)
    monkeypatch.setattr(gravacao, "_gravar_bloco", gravar_bloco)
    audio = ouvir.gravar_ate_silencio(bloco_segundos=0.12, silencio_limite=1.5, limiar_fala=0.012)
    assert audio.size > 0
    assert len(gravados) < len(blocos)


def test_gravar_ate_silencio_sem_fala_devolve_vazio(monkeypatch) -> None:
    _sem_fluxo(monkeypatch)
    monkeypatch.setattr(gravacao, "indice_entrada", lambda: 0)
    monkeypatch.setattr(gravacao, "_canais_entrada", lambda indice: 1)
    monkeypatch.setattr(gravacao, "_gravar_bloco", lambda *args: np.zeros(1920, dtype=np.float32))
    audio = ouvir.gravar_ate_silencio(
        max_segundos=2.0,
        bloco_segundos=0.12,
        espera_sem_voz=0.5,
        limiar_fala=0.012,
    )
    assert audio.size == 0


def test_gravar_ate_silencio_sem_blocos_devolve_vazio(monkeypatch) -> None:
    _sem_fluxo(monkeypatch)
    monkeypatch.setattr(gravacao, "indice_entrada", lambda: 0)
    monkeypatch.setattr(gravacao, "_canais_entrada", lambda indice: 1)
    monkeypatch.setattr(gravacao, "_gravar_bloco", lambda *args: np.zeros(10, dtype=np.float32))
    assert ouvir.gravar_ate_silencio(max_segundos=0.0).size == 0


def test_fragmento_curto_nao_e_aceito_como_fala_final(monkeypatch) -> None:
    fala = np.full(1920, 0.4, dtype=np.float32)
    silencio = np.zeros(1920, dtype=np.float32)
    blocos = [fala] * 3 + [silencio] * 40
    fila = iter(blocos)
    gravados: list[np.ndarray] = []

    def gravar_bloco(*args):
        pedaco = next(fila)
        gravados.append(pedaco)
        return pedaco

    _sem_fluxo(monkeypatch)
    monkeypatch.setattr(gravacao, "indice_entrada", lambda: 0)
    monkeypatch.setattr(gravacao, "_canais_entrada", lambda indice: 1)
    monkeypatch.setattr(gravacao, "_gravar_bloco", gravar_bloco)
    ouvir.gravar_ate_silencio(bloco_segundos=0.12, silencio_limite=1.7, limiar_fala=0.012)
    assert len(gravados) * 0.12 > 1.6
