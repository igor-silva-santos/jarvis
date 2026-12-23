"""Escolha automática do microfone, sem aparelho de verdade."""

import sys
import types

import numpy as np
import pytest

from voice import melhor_microfone
from voice.melhor_microfone import (
    _host,
    _nota,
    _pulavel,
    entrada_ruim,
    escolher_indice,
    indices_para_medir,
)


def test_prefere_fifine_mesmo_com_pico_menor() -> None:
    medicoes = [
        (3, "Microfone (USBAudio1.0)", 0.02),
        (36, "Microfone (Fifine Microphone)", 0.004),
    ]
    assert escolher_indice(medicoes, atual=3) == 36


def test_mantem_fifine_ja_escolhido() -> None:
    medicoes = [
        (36, "Microfone (Fifine Microphone)", 0.004),
        (3, "Microfone (USBAudio1.0)", 0.02),
    ]
    assert escolher_indice(medicoes, atual=36) == 36


def test_prefere_quem_tem_sinal() -> None:
    medicoes = [
        (1, "SteelSeries Sonar - Microphone", 0.0),
        (3, "Microfone (USBAudio1.0)", 0.004),
        (14, "Microfone (Iriun Webcam)", 0.0),
    ]
    assert escolher_indice(medicoes, atual=1) == 3


def test_nao_troca_se_o_atual_ja_e_parecido() -> None:
    medicoes = [
        (3, "Microfone (USBAudio1.0)", 0.004),
        (15, "Microfone (USBAudio1.0)", 0.006),
    ]
    assert escolher_indice(medicoes, atual=3) == 3


def test_troca_o_mudo_por_um_microfone_de_verdade_mesmo_em_silencio() -> None:
    medicoes = [
        (0, "Mapeador de som da Microsoft - Input", 0.0),
        (3, "Microfone (USBAudio1.0)", 0.0),
    ]
    assert escolher_indice(medicoes, atual=0) == 3


def test_ignora_mapeador_e_wdm() -> None:
    dispositivos = [
        {"name": "Mapeador de som da Microsoft - Input", "max_input_channels": 2, "hostapi": 0},
        {"name": "Microfone (USBAudio1.0)", "max_input_channels": 1, "hostapi": 0},
        {"name": "Microfone (USBAudio1.0)", "max_input_channels": 2, "hostapi": 1},
    ]
    hosts = [{"name": "MME"}, {"name": "Windows WDM-KS"}]
    assert indices_para_medir(dispositivos, hosts) == [1]


def test_line_in_e_ruim() -> None:
    assert entrada_ruim("Entrada (Realtek HD Audio Line input)")
    assert not entrada_ruim("Microfone (USBAudio1.0)")


def test_entrada_ruim_ignora_maiusculas() -> None:
    assert entrada_ruim("STEREO MIX")
    assert not entrada_ruim("Headset Microphone")


def test_sem_medicao_mantem_o_atual() -> None:
    assert escolher_indice([(1, "Microfone", None)], atual=1) == 1
    assert escolher_indice([(1, "Microfone", None)], atual=None) is None


def test_atual_desconhecido_troca_pelo_melhor() -> None:
    medicoes = [(1, "Microfone A", 0.001), (3, "Microfone B", 0.002)]
    assert escolher_indice(medicoes, atual=99) == 3


def test_troca_so_quando_o_melhor_e_tres_vezes_maior() -> None:
    assert escolher_indice([(1, "Microfone A", 0.0010), (3, "Microfone B", 0.0028)], atual=1) == 1
    assert escolher_indice([(1, "Microfone A", 0.0010), (3, "Microfone B", 0.0031)], atual=1) == 3


def test_troca_quando_o_atual_e_ruim_mesmo_com_pico_maior() -> None:
    medicoes = [(0, "Stereo Mix (Realtek)", 0.0010), (3, "Microfone (USBAudio1.0)", 0.0008)]
    assert escolher_indice(medicoes, atual=0) == 3


def test_nota_penaliza_entrada_ruim() -> None:
    assert _nota((0, "Stereo Mix", 0.001)) < _nota((3, "Microfone USB", 0.001))


def test_indices_para_medir_pula_sem_entrada_e_cai_no_fallback() -> None:
    dispositivos = [
        {"name": "Alto-falante", "max_input_channels": 0},
        {"name": "Mapeador de som da Microsoft - Input", "max_input_channels": 2},
    ]
    assert indices_para_medir(dispositivos, []) == [1]


def test_host_vazio_sem_lista_ou_sem_hostapi() -> None:
    assert _host({"name": "x"}, None) == ""
    assert _host({"name": "x"}, []) == ""
    assert _host({"name": "x", "hostapi": 1}, [{"name": "MME"}, {"name": "WASAPI"}]) == "WASAPI"


def test_pulavel_por_host_ou_nome() -> None:
    assert _pulavel("Microfone bom", "Windows WDM-KS")
    assert _pulavel("Driver de captura", "")
    assert not _pulavel("Microfone (USBAudio1.0)", "MME")


def _sd_falso(monkeypatch, info: dict) -> None:
    monkeypatch.setitem(
        sys.modules,
        "sounddevice",
        types.SimpleNamespace(query_devices=lambda indice=None: info),
    )


def test_medir_devolve_o_pico(monkeypatch) -> None:
    _sd_falso(monkeypatch, {"max_input_channels": 1, "default_samplerate": 16000})
    monkeypatch.setattr(
        melhor_microfone,
        "_gravar",
        lambda sd, indice, canais, taxa: np.array([0.1, -0.3], dtype=np.float32),
    )
    assert melhor_microfone._medir(0) == pytest.approx(0.3)


def test_medir_mistura_estereo(monkeypatch) -> None:
    _sd_falso(monkeypatch, {"max_input_channels": 2, "default_samplerate": 16000})
    audio = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    monkeypatch.setattr(melhor_microfone, "_gravar", lambda sd, indice, canais, taxa: audio)
    assert melhor_microfone._medir(0) == 0.5


def test_medir_devolve_zero_para_audio_vazio(monkeypatch) -> None:
    _sd_falso(monkeypatch, {"max_input_channels": 1, "default_samplerate": 16000})
    monkeypatch.setattr(
        melhor_microfone, "_gravar", lambda sd, indice, canais, taxa: np.zeros(0, dtype=np.float32)
    )
    assert melhor_microfone._medir(0) == 0.0


def test_medir_tenta_a_taxa_nativa_quando_a_gravacao_falha(monkeypatch) -> None:
    _sd_falso(monkeypatch, {"max_input_channels": 1, "default_samplerate": 44100})
    taxas = []

    def gravar(sd, indice, canais, taxa):
        taxas.append(taxa)
        return None if taxa == 16000 else np.array([0.5], dtype=np.float32)

    monkeypatch.setattr(melhor_microfone, "_gravar", gravar)
    assert melhor_microfone._medir(0) == 0.5
    assert taxas == [16000, 44100]


def test_medir_devolve_none_sem_audio_ou_com_erro(monkeypatch) -> None:
    _sd_falso(monkeypatch, {"max_input_channels": 1, "default_samplerate": 16000})
    monkeypatch.setattr(melhor_microfone, "_gravar", lambda *a: None)
    assert melhor_microfone._medir(0) is None

    def explode(*args):
        raise RuntimeError("aparelho sumiu")

    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(query_devices=explode))
    assert melhor_microfone._medir(0) is None


def _preparar_usar(monkeypatch, atual: int, picos: dict[int, float]) -> list[tuple]:
    dispositivos = [
        {"name": "Mic A", "max_input_channels": 1, "hostapi": 0},
        {"name": "Mic B", "max_input_channels": 1, "hostapi": 0},
    ]
    sd = types.SimpleNamespace(
        query_devices=lambda: dispositivos,
        query_hostapis=lambda: [{"name": "MME"}],
    )
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    medidos = []
    monkeypatch.setattr(
        melhor_microfone, "_medir", lambda indice: medidos.append(indice) or picos[indice]
    )
    monkeypatch.setattr(melhor_microfone, "_rebuscou", False)
    from voice import dispositivos as modulo

    monkeypatch.setattr(modulo, "indice_entrada", lambda: atual)
    escolhas = []
    monkeypatch.setattr(
        modulo,
        "definir_entrada",
        lambda indice, nome_busca=None: escolhas.append((indice, nome_busca)),
    )
    return escolhas, medidos


def test_usar_melhor_troca_e_guarda_o_nome(monkeypatch, capsys) -> None:
    escolhas, medidos = _preparar_usar(monkeypatch, atual=0, picos={0: 0.001, 1: 0.01})
    assert melhor_microfone.usar_melhor() == 1
    assert escolhas == [(1, "Mic B")]
    assert medidos == [0, 1]
    assert "Mic B" in capsys.readouterr().out


def test_usar_melhor_mantem_quando_o_atual_e_parecido(monkeypatch) -> None:
    escolhas, _ = _preparar_usar(monkeypatch, atual=0, picos={0: 0.01, 1: 0.011})
    assert melhor_microfone.usar_melhor() == 0
    assert escolhas == []


def test_usar_melhor_rebusca_so_uma_vez(monkeypatch, capsys) -> None:
    escolhas, medidos = _preparar_usar(monkeypatch, atual=0, picos={0: 0.001, 1: 0.01})
    assert melhor_microfone.usar_melhor(rebusca=True) == 1
    capsys.readouterr()
    assert melhor_microfone.usar_melhor(rebusca=True) == 0
    assert len(medidos) == 2
    assert escolhas == [(1, "Mic B")]
