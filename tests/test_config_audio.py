"""Testes de config/audio.yaml."""

from pathlib import Path

from voice.config_audio import carregar, gravar_parcial, salvar


def test_gravar_preserva_voz_e_velocidade(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    gravar_parcial(caminho, entrada=2, saida=4, voz="pf_dora", velocidade=0.9)
    gravar_parcial(caminho, entrada=30)
    dados = carregar(caminho)
    assert dados["entrada"] == 30
    assert dados["saida"] == 4
    assert dados["voz"] == "pf_dora"
    assert dados["velocidade"] == 0.9


def test_carregar_sem_arquivo_devolve_os_padroes(tmp_path: Path) -> None:
    dados = carregar(tmp_path / "nao-existe.yaml")
    assert dados["voz"] == "pm_santa"
    assert dados["velocidade"] == 0.92
    assert dados["motor"] == "kokoro"
    assert dados["clone_idioma"] == "pt"
    assert dados["clone_dispositivo"] == "cpu"
    assert dados["clone_velocidade"] == 1.0
    assert dados["amostra_voz"] == ""
    assert dados["fala_rapida"] is True
    assert dados["whisper_model"] == "small"
    assert dados["whisper_dispositivo"] == "cpu"


def test_carregar_converte_os_tipos(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    caminho.write_text(
        "# comentário\n"
        "entrada: 3\n"
        "saida: 5\n"
        "velocidade: 1.05\n"
        "fala_rapida: sim\n"
        "limite_fala_rapida: 120\n"
        "voz: pm_alex\n"
        "linha sem dois pontos\n",
        encoding="utf-8",
    )
    dados = carregar(caminho)
    assert dados["entrada"] == 3
    assert dados["saida"] == 5
    assert dados["velocidade"] == 1.05
    assert dados["fala_rapida"] is True
    assert dados["limite_fala_rapida"] == 120
    assert dados["voz"] == "pm_alex"


def test_gravar_parcial_guarda_e_limpa_os_nomes(tmp_path: Path) -> None:
    caminho = tmp_path / "sub" / "audio.yaml"
    gravar_parcial(caminho, entrada=1, entrada_nome="Microfone USB", saida=2, saida_nome="Fone")
    dados = carregar(caminho)
    assert dados["entrada_nome"] == "Microfone USB"
    assert dados["saida_nome"] == "Fone"
    gravar_parcial(caminho, entrada=3, limpar_entrada_nome=True)
    dados = carregar(caminho)
    assert dados["entrada"] == 3
    assert "entrada_nome" not in dados
    assert dados["saida_nome"] == "Fone"
    gravar_parcial(caminho, saida=9, limpar_saida_nome=True, motor="sapi")
    dados = carregar(caminho)
    assert dados["saida"] == 9
    assert "saida_nome" not in dados
    assert dados["motor"] == "sapi"


def test_salvar_mantem_chaves_fora_da_ordem_e_bools_minusculos(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar({"voz": "pf_dora", "extra": "valor", "som_pensando": False}, caminho)
    texto = caminho.read_text(encoding="utf-8")
    assert "som_pensando: false" in texto
    assert "extra: valor" in texto
    assert texto.index("voz: pf_dora") < texto.index("extra: valor")


def test_carregar_le_as_chaves_da_voz_clonada(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    caminho.write_text(
        "motor: clone\n"
        "amostra_voz: C:\\Users\\Igor\\AppData\\Local\\jarvis-casa\\voz\\amostra.wav\n"
        "clone_idioma: pt\n"
        "clone_dispositivo: cpu\n",
        encoding="utf-8",
    )
    dados = carregar(caminho)
    assert dados["motor"] == "clone"
    assert dados["amostra_voz"].endswith("amostra.wav")
    assert dados["clone_idioma"] == "pt"
    assert dados["clone_dispositivo"] == "cpu"


def test_salvar_grava_as_chaves_da_voz_clonada(tmp_path: Path) -> None:
    caminho = tmp_path / "audio.yaml"
    salvar(
        {
            "motor": "clone",
            "amostra_voz": "D:\\voz\\amostra.wav",
            "clone_idioma": "pt",
            "clone_dispositivo": "cpu",
        },
        caminho,
    )
    texto = caminho.read_text(encoding="utf-8")
    assert "motor: clone" in texto
    assert "amostra_voz: D:\\voz\\amostra.wav" in texto
    assert texto.index("motor: clone") < texto.index("amostra_voz:")
