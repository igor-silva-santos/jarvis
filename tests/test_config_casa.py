"""Leitura de config/casa.yaml, sem token no arquivo."""

from pathlib import Path

from voice.config_casa import carregar, token, url_base


def test_sem_arquivo_usa_padrao_local(tmp_path: Path) -> None:
    dados = carregar(tmp_path / "nao-existe.yaml")
    assert dados["url"] == "http://127.0.0.1:8123"
    assert dados["ativo"] is True
    assert url_base(dados) == "http://127.0.0.1:8123"


def test_le_url_e_desliga(tmp_path: Path) -> None:
    caminho = tmp_path / "casa.yaml"
    caminho.write_text(
        "url: http://127.0.0.1:8123/\nativo: nao\ntimeout_segundos: 4\n# comentario\n",
        encoding="utf-8",
    )
    dados = carregar(caminho)
    assert dados["ativo"] is False
    assert dados["timeout_segundos"] == 4
    assert url_base(dados) == "http://127.0.0.1:8123"


def test_token_vem_so_do_ambiente(monkeypatch) -> None:
    monkeypatch.delenv("JARVIS_HA_TOKEN", raising=False)
    assert token() == ""
    monkeypatch.setenv("JARVIS_HA_TOKEN", "  abc  ")
    assert token() == "abc"


def test_arquivo_do_repositorio_nao_tem_token() -> None:
    texto = Path("config/casa.yaml").read_text(encoding="utf-8")
    assert "JARVIS_HA_TOKEN" in texto
    assert "Bearer" not in texto
    assert "token:" not in texto.lower()
