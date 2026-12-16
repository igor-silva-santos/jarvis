"""Testes da escolha de microfone e alto-falante."""

from pathlib import Path

from voice.config_audio import carregar, salvar
from voice.dispositivos import buscar_indice, escolher, gravar, ler, resolver_entrada


def test_escolhe_os_padroes_quando_tem_canal() -> None:
    dispositivos = [
        {"name": "alto", "max_input_channels": 0, "max_output_channels": 2},
        {"name": "mic", "max_input_channels": 1, "max_output_channels": 0},
    ]
    assert escolher(dispositivos, (1, 0)) == (1, 0)


def test_pula_o_padrao_sem_canal() -> None:
    dispositivos = [
        {"name": "mudo", "max_input_channels": 0, "max_output_channels": 0},
        {"name": "mic", "max_input_channels": 2, "max_output_channels": 2},
    ]
    assert escolher(dispositivos, (0, 0)) == (1, 1)


def test_grava_e_le_os_indices(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    gravar(caminho, 2, 4)
    assert ler(caminho) == (2, 4)


def test_busca_microfone_por_nome() -> None:
    dispositivos = [
        {"name": "Realtek", "max_input_channels": 2, "max_output_channels": 0},
        {"name": "USBAudio1.0", "max_input_channels": 1, "max_output_channels": 0},
    ]
    assert buscar_indice(dispositivos, "usb", saida=False) == 1


def test_resolver_ignora_indice_se_o_nome_nao_bate(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar({"entrada": 0, "entrada_nome": "USBAudio", "saida": 4}, caminho)
    dispositivos = [
        {
            "name": "SteelSeries Sonar - Microphone",
            "max_input_channels": 1,
            "max_output_channels": 0,
        },
        {"name": "Microfone (USBAudio1.0)", "max_input_channels": 1, "max_output_channels": 0},
    ]
    assert resolver_entrada(dispositivos, caminho) == 1


def test_resolver_entrada_por_nome_no_yaml(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar({"entrada": 99, "entrada_nome": "USBAudio", "saida": 4}, caminho)
    dispositivos = [
        {"name": "Outro", "max_input_channels": 1, "max_output_channels": 0},
        {"name": "Mic USBAudio1.0", "max_input_channels": 1, "max_output_channels": 0},
    ]
    assert resolver_entrada(dispositivos, caminho) == 1


def test_salvar_mantem_chaves_de_gravacao(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar(
        {"entrada": 1, "saida": 2, "modo_gravacao": "silencio", "whisper_model": "small"}, caminho
    )
    dados = carregar(caminho)
    assert dados["modo_gravacao"] == "silencio"
    assert dados["whisper_model"] == "small"
