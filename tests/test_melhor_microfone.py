"""Escolha automática do microfone, sem aparelho de verdade."""

from voice.melhor_microfone import (
    _host,
    _nota,
    _pulavel,
    entrada_ruim,
    escolher_indice,
    indices_para_medir,
)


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
