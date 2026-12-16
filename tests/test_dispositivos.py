"""Testes da escolha de microfone e alto-falante."""

import sys
import types
from pathlib import Path

from voice import dispositivos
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


_DISPOSITIVOS_CLI = [
    {"name": "mic", "max_input_channels": 1, "max_output_channels": 0},
    {"name": "alto", "max_input_channels": 0, "max_output_channels": 2},
]


def _preparar_main(monkeypatch, argv: list[str], padrao: tuple[int, int] = (1, 0)) -> None:
    sd = types.SimpleNamespace(
        query_devices=lambda indice=None: (
            _DISPOSITIVOS_CLI if indice is None else _DISPOSITIVOS_CLI[indice]
        ),
        default=types.SimpleNamespace(device=padrao),
    )
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    monkeypatch.setattr(sys, "argv", ["dispositivos.py", *argv])
    monkeypatch.setattr(dispositivos, "resolver_entrada", lambda lista: 0)
    monkeypatch.setattr(dispositivos, "resolver_saida", lambda lista: 1)


def test_main_atual_mostra_o_config(monkeypatch, capsys) -> None:
    _preparar_main(monkeypatch, ["--atual"])
    assert dispositivos.main() == 0
    saida = capsys.readouterr().out
    assert "Microfone: 0" in saida
    assert "Saída: 1" in saida


def test_main_list_mostra_os_microfones(monkeypatch, capsys) -> None:
    _preparar_main(monkeypatch, ["--list"])
    assert dispositivos.main() == 0
    assert "mic" in capsys.readouterr().out


def test_main_list_saida_mostra_os_alto_falantes(monkeypatch, capsys) -> None:
    _preparar_main(monkeypatch, ["--list-saida"])
    assert dispositivos.main() == 0
    assert "alto" in capsys.readouterr().out


def test_main_nome_e_indices_gravam_sem_tocar_no_config(monkeypatch) -> None:
    chamadas = []
    _preparar_main(monkeypatch, ["--nome", "USB"])
    monkeypatch.setattr(
        dispositivos, "definir_por_nome", lambda texto, saida: chamadas.append((texto, saida))
    )
    assert dispositivos.main() == 0
    assert chamadas == [("USB", False)]

    _preparar_main(monkeypatch, ["--entrada", "3"])
    monkeypatch.setattr(dispositivos, "definir_entrada", lambda indice: chamadas.append(indice))
    assert dispositivos.main() == 0
    assert chamadas[-1] == 3

    _preparar_main(monkeypatch, ["--saida", "4"])
    monkeypatch.setattr(dispositivos, "definir_saida", lambda indice: chamadas.append(indice))
    assert dispositivos.main() == 0
    assert chamadas[-1] == 4


def test_main_teste_grava_e_transcreve(monkeypatch, capsys) -> None:
    from voice import ouvir

    _preparar_main(monkeypatch, ["--teste"])
    chamadas = []
    monkeypatch.setattr(ouvir, "gravar_automatico", lambda: chamadas.append("gravar") or "audio")
    monkeypatch.setattr(ouvir, "diagnosticar", lambda audio: chamadas.append("diagnosticar"))
    monkeypatch.setattr(ouvir, "transcrever", lambda audio: chamadas.append("transcrever") or "")
    assert dispositivos.main() == 0
    assert chamadas == ["gravar", "diagnosticar", "transcrever"]
    assert "(nada reconhecido)" in capsys.readouterr().out


def test_main_sem_argumentos_escolhe_e_salva(monkeypatch, capsys) -> None:
    salvo = []
    _preparar_main(monkeypatch, [])
    monkeypatch.setattr(dispositivos, "escolher", lambda lista, padrao: (0, 1))
    monkeypatch.setattr(
        dispositivos, "gravar", lambda caminho, entrada, saida: salvo.append((entrada, saida))
    )
    assert dispositivos.main() == 0
    assert salvo == [(0, 1)]
    assert "Entrada 0, saída 1" in capsys.readouterr().out
