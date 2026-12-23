"""Cliente HTTP dos cérebros OpenJarvis e OpenUltron."""

import json
from unittest.mock import patch

from voice import cerebros


class _Resposta:
    def __init__(self, corpo: bytes, status: int = 200) -> None:
        self.status = status
        self._corpo = corpo

    def read(self) -> bytes:
        return self._corpo

    def __enter__(self) -> "_Resposta":
        return self

    def __exit__(self, *_a: object) -> None:
        return None


def test_urls_padrao_separadas() -> None:
    cfg = {
        "url_openjarvis": "http://127.0.0.1:8000",
        "url_openultron": "http://127.0.0.1:8001",
    }
    assert cerebros.url_saude("jarvis", cfg) == "http://127.0.0.1:8000/health"
    assert cerebros.url_chat("ultron", cfg) == "http://127.0.0.1:8001/v1/chat/completions"


def test_no_ar_falso_quando_a_conexao_falha() -> None:
    with patch("voice.cerebros.http_local.abrir", side_effect=OSError("fora")):
        assert cerebros.no_ar("jarvis") is False


def test_no_ar_espera_health_lento_em_health() -> None:
    visto: dict[str, object] = {}

    def _abrir(alvo, timeout=0):
        visto["url"] = alvo if isinstance(alvo, str) else alvo.full_url
        visto["timeout"] = timeout
        return _Resposta(b'{"status":"ok"}')

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        assert cerebros.no_ar("ultron") is True
    assert str(visto["url"]).endswith("/health")
    assert "8001" in str(visto["url"])
    assert float(visto["timeout"]) >= 3.0


def test_perguntar_sem_servidor_explica_a_porta() -> None:
    with patch("voice.cerebros.http_local.abrir", side_effect=OSError("fora")):
        texto, diagnostico = cerebros.perguntar("ultron", "que horas são", [])
    assert texto is None
    assert "8001" in diagnostico
    assert "OpenUltron" in diagnostico


def test_perguntar_le_a_resposta_openai() -> None:
    corpo = json.dumps(
        {"choices": [{"message": {"content": "São dez horas."}}]}
    ).encode("utf-8")

    def _abrir(pedido, timeout=0):
        url = pedido if isinstance(pedido, str) else pedido.full_url
        if str(url).endswith("/health"):
            return _Resposta(b'{"status":"ok"}')
        return _Resposta(corpo)

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        texto, diagnostico = cerebros.perguntar("jarvis", "que horas são", [])
    assert texto == "São dez horas."
    assert diagnostico == ""


def test_perguntar_tenta_chat_se_health_do_start_falhou() -> None:
    corpo = json.dumps(
        {"choices": [{"message": {"content": "São dez horas."}}]}
    ).encode("utf-8")
    visto: list[str] = []

    def _abrir(pedido, timeout=0):
        url = str(pedido if isinstance(pedido, str) else pedido.full_url)
        visto.append(url)
        if url.endswith("/health"):
            raise OSError("health lento")
        return _Resposta(corpo)

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        texto, diagnostico = cerebros.perguntar("jarvis", "que horas são", [])
    assert texto == "São dez horas."
    assert diagnostico == ""
    assert any(item.endswith("/v1/chat/completions") for item in visto)
    assert any("8000" in item for item in visto)


def test_perguntar_ultron_usa_porta_8001_e_modelo_do_ultron() -> None:
    corpo = json.dumps(
        {"choices": [{"message": {"content": "Céu limpo."}}]}
    ).encode("utf-8")
    visto: dict[str, object] = {}

    def _abrir(pedido, timeout=0):
        url = str(pedido if isinstance(pedido, str) else pedido.full_url)
        if url.endswith("/health"):
            return _Resposta(b'{"status":"ok"}')
        visto["url"] = url
        visto["payload"] = json.loads(pedido.data.decode("utf-8"))
        visto["timeout"] = timeout
        return _Resposta(corpo)

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        texto, diagnostico = cerebros.perguntar("ultron", "o clima", [])
    assert texto == "Céu limpo."
    assert diagnostico == ""
    assert "8001" in str(visto["url"])
    assert visto["payload"]["model"] == "nemotron-mini:latest"
    assert visto["payload"]["agent"] == "simple"
    assert visto["payload"]["stream"] is False
    sistema = visto["payload"]["messages"][0]
    usuario = visto["payload"]["messages"][-1]["content"]
    assert sistema["role"] == "system"
    assert "America/Sao_Paulo" in sistema["content"]
    assert "português do Brasil" in sistema["content"]
    assert "nunca em inglês" in sistema["content"]
    assert "24 horas" in sistema["content"]
    assert "o clima" in usuario
    assert "Pedido completo do usuário:" in usuario
    assert "português do Brasil" in usuario
    assert "America/Sao_Paulo" in usuario or "/" in usuario
    assert float(visto["timeout"]) >= 25.0


def test_perguntar_jarvis_usa_porta_8000() -> None:
    corpo = json.dumps(
        {"choices": [{"message": {"content": "São dez horas."}}]}
    ).encode("utf-8")
    visto: dict[str, str] = {}

    def _abrir(pedido, timeout=0):
        url = str(pedido if isinstance(pedido, str) else pedido.full_url)
        if url.endswith("/health"):
            visto["health"] = url
            return _Resposta(b'{"status":"ok"}')
        visto["chat"] = url
        return _Resposta(corpo)

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        texto, _diagnostico = cerebros.perguntar("jarvis", "que horas são", [])
    assert texto == "São dez horas."
    assert visto["health"] == "http://127.0.0.1:8000/health"
    assert visto["chat"] == "http://127.0.0.1:8000/v1/chat/completions"


def test_payload_leva_relogio_local_e_agente_simple() -> None:
    corpo = cerebros.montar_corpo("jarvis", "que horas são", [])
    assert corpo["agent"] == "simple"
    assert corpo["stream"] is False
    assert corpo["max_tokens"] == 160
    textos = " ".join(item["content"] for item in corpo["messages"])
    assert "America/Sao_Paulo" in textos
    assert "que horas são" in corpo["messages"][-1]["content"]
    assert "Pedido completo do usuário:" in corpo["messages"][-1]["content"]
    from datetime import datetime

    from voice.relogio_local import agora

    hoje = agora()
    assert hoje.strftime("%d/%m/%Y") in textos
    assert isinstance(hoje, datetime)


def test_timeout_curto_se_health_falhou() -> None:
    visto: dict[str, float] = {}

    def _abrir(pedido, timeout=0):
        url = str(pedido if isinstance(pedido, str) else pedido.full_url)
        if url.endswith("/health"):
            raise OSError("health fora")
        visto["timeout"] = float(timeout)
        raise OSError("chat fora")

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        texto, diagnostico = cerebros.perguntar("ultron", "que horas são", [])
    assert texto is None
    assert "8001" in diagnostico
    assert visto["timeout"] <= 12.0


def test_payload_ultron_leva_pesquisa_completa_da_musica() -> None:
    pedido = "Morreu? pesquise a música do Alok para mim, no YouTube Music"
    corpo = cerebros.montar_corpo("ultron", pedido, [])
    usuario = corpo["messages"][-1]["content"]
    sistema = corpo["messages"][0]["content"]
    assert "música do Alok" in usuario
    assert "YouTube Music" in usuario
    assert "Pedido completo do usuário:" in usuario
    assert "português do Brasil" in sistema
    assert corpo["agent"] == "simple"


def test_perguntar_ultron_hora_em_ingles_sai_em_portugues() -> None:
    ingles = (
        "The current time in the user's time zone is 10:44 PM on Wednesday, "
        "December 23, 2026, in the America/Sao_Paulo time zone."
    )
    corpo = json.dumps({"choices": [{"message": {"content": ingles}}]}).encode("utf-8")

    def _abrir(pedido, timeout=0):
        url = str(pedido if isinstance(pedido, str) else pedido.full_url)
        if url.endswith("/health"):
            return _Resposta(b'{"status":"ok"}')
        return _Resposta(corpo)

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        texto, diagnostico = cerebros.perguntar("ultron", "que horas são", [])
    assert diagnostico == ""
    assert texto is not None
    assert "PM" not in texto
    assert texto.startswith("São ")
    assert "h" in texto


def test_perguntar_trata_json_invalido() -> None:
    def _abrir(pedido, timeout=0):
        url = pedido if isinstance(pedido, str) else pedido.full_url
        if str(url).endswith("/health"):
            return _Resposta(b'{"status":"ok"}')
        return _Resposta(b"nao-e-json")

    with patch("voice.cerebros.http_local.abrir", side_effect=_abrir):
        texto, diagnostico = cerebros.perguntar("jarvis", "oi", [])
    assert texto is None
    assert "OpenJarvis" in diagnostico
