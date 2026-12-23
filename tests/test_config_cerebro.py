"""Testes do config/cerebro.yaml."""

from pathlib import Path

from voice.config_cerebro import carregar


def test_sem_arquivo_devolve_os_padroes(tmp_path: Path) -> None:
    dados = carregar(tmp_path / "nao-existe.yaml")
    assert dados["modelo"] == "qwen3.5:4b"
    assert dados["preferir_openjarvis"] is False
    assert dados["url_openjarvis"] == "http://127.0.0.1:8000"
    assert dados["url_openultron"] == "http://127.0.0.1:8001"
    assert dados["modelo_openultron"] == "nemotron-mini:latest"
    assert dados["segundos_saude"] == 5
    assert dados["segundos_openjarvis"] == 60
    assert dados["usar_nuvem"] is False
    assert dados["segundos_nuvem"] == 20


def test_converte_int_e_bool(tmp_path: Path) -> None:
    caminho = tmp_path / "cerebro.yaml"
    caminho.write_text(
        "segundos_antes_leve: 10\npreferir_openjarvis: nao\nmodelo: outro\nlinha sem dois pontos\n",
        encoding="utf-8",
    )
    dados = carregar(caminho)
    assert dados["segundos_antes_leve"] == 10
    assert dados["preferir_openjarvis"] is False
    assert dados["modelo"] == "outro"
