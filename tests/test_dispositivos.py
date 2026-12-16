"""Testes da escolha de microfone e alto-falante."""

from pathlib import Path

from voice.config_audio import carregar, salvar
from voice.dispositivos import (
    _com_canal,
    _confere_nome,
    _indice_valido,
    _marcador,
    buscar_indice,
    descrever,
    escolher,
    gravar,
    ler,
    listar_entradas,
    listar_saidas,
    nome_entrada,
    resolver_entrada,
    resolver_saida,
)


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


def test_descrever_formata_as_linhas() -> None:
    dispositivos = [
        {"name": "alto", "max_input_channels": 0, "max_output_channels": 2},
        {"name": "mic", "max_input_channels": 1, "max_output_channels": 0},
    ]
    assert descrever(dispositivos) == "0: alto entrada=0 saida=2\n1: mic entrada=1 saida=0"


def test_listar_entradas_marca_a_em_uso_e_avisa_quando_vazio() -> None:
    dispositivos = [
        {"name": "alto", "max_input_channels": 0, "max_output_channels": 2},
        {"name": "mic", "max_input_channels": 1, "max_output_channels": 0},
    ]
    texto = listar_entradas(dispositivos, ativo=1)
    assert "1: mic *" in texto
    assert "0:" not in texto
    assert "microfone em uso" in texto
    assert listar_entradas([]) == "(nenhum microfone encontrado)"


def test_listar_saidas_marca_a_em_uso_e_avisa_quando_vazio() -> None:
    dispositivos = [
        {"name": "alto", "max_input_channels": 0, "max_output_channels": 2},
        {"name": "mic", "max_input_channels": 1, "max_output_channels": 0},
    ]
    texto = listar_saidas(dispositivos, ativo=0)
    assert "0: alto *" in texto
    assert "saída em uso" in texto
    assert listar_saidas([]) == "(nenhum alto-falante encontrado)"


def test_marcador() -> None:
    assert _marcador(1, None) == ""
    assert _marcador(1, 1) == " *"
    assert _marcador(1, 2) == ""


def test_buscar_indice_texto_vazio_ou_sem_canal() -> None:
    dispositivos = [
        {"name": "alto", "max_input_channels": 0, "max_output_channels": 2},
        {"name": "Fone USB", "max_input_channels": 0, "max_output_channels": 1},
    ]
    assert buscar_indice(dispositivos, "  ") is None
    assert buscar_indice(dispositivos, "usb", saida=True) == 1
    assert buscar_indice(dispositivos, "usb", saida=False) is None


def test_indice_valido_e_confere_nome() -> None:
    dispositivos = [{"name": "Microfone USB", "max_input_channels": 1, "max_output_channels": 0}]
    assert _indice_valido(dispositivos, 0, "max_input_channels")
    assert not _indice_valido(dispositivos, -1, "max_input_channels")
    assert not _indice_valido(dispositivos, 5, "max_input_channels")
    assert not _indice_valido(dispositivos, 0, "max_output_channels")
    assert _confere_nome(dispositivos, 0, "")
    assert _confere_nome(dispositivos, 0, "usb")
    assert not _confere_nome(dispositivos, 0, "Realtek")


def test_resolver_entrada_cai_no_nome_quando_o_indice_nao_vale(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar({"entrada": 50, "entrada_nome": "USBAudio"}, caminho)
    dispositivos = [{"name": "Mic USBAudio1.0", "max_input_channels": 1, "max_output_channels": 0}]
    assert resolver_entrada(dispositivos, caminho) == 0


def test_resolver_entrada_sem_indice_valido_nem_nome(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar({"entrada": 50, "voz": "pm_santa"}, caminho)
    assert resolver_entrada([], caminho) is None


def test_resolver_saida_por_indice_e_por_nome(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    dispositivos = [{"name": "Fone USB", "max_input_channels": 0, "max_output_channels": 1}]
    salvar({"saida": 0}, caminho)
    assert resolver_saida(dispositivos, caminho) == 0
    salvar({"saida": 99, "saida_nome": "fone"}, caminho)
    assert resolver_saida(dispositivos, caminho) == 0
    salvar({"saida": 99, "saida_nome": "inexistente"}, caminho)
    assert resolver_saida(dispositivos, caminho) is None


def test_com_canal_cai_no_primeiro_com_canal() -> None:
    dispositivos = [
        {"name": "alto", "max_input_channels": 0, "max_output_channels": 2},
        {"name": "mic", "max_input_channels": 1, "max_output_channels": 0},
    ]
    assert _com_canal(dispositivos, 0, "max_input_channels") == 1
    assert _com_canal(dispositivos, 5, "max_input_channels") == 1
    assert _com_canal(dispositivos, 0, "max_output_channels") == 0
    assert _com_canal([], 0, "max_input_channels") is None


def test_nome_entrada_none_nao_importa_sounddevice() -> None:
    assert nome_entrada(None) == "(padrão do Windows)"


def test_ler_sem_chaves_devolve_none(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar({"voz": "pm_santa"}, caminho)
    assert ler(caminho) is None
