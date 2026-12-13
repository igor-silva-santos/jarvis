"""Testes de config/audio.yaml."""

from pathlib import Path

from voice.config_audio import carregar, gravar_parcial


def test_gravar_preserva_voz_e_velocidade(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    gravar_parcial(caminho, entrada=2, saida=4, voz="pf_dora", velocidade=0.9)
    gravar_parcial(caminho, entrada=30)
    dados = carregar(caminho)
    assert dados["entrada"] == 30
    assert dados["saida"] == 4
    assert dados["voz"] == "pf_dora"
    assert dados["velocidade"] == 0.9
