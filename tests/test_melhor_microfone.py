"""Escolha automática do microfone, sem aparelho de verdade."""

from voice.melhor_microfone import escolher_indice, entrada_ruim, indices_para_medir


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
