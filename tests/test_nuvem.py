"""Testes da nuvem gratuita, sem rede real."""

from unittest.mock import patch

from voice import nuvem

CFG = {
    "usar_nuvem": True,
    "segundos_nuvem": 20,
    "modelo_nuvem_nvidia": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "modelo_nuvem_openrouter": "openrouter/free",
}


def test_desligada_sem_confirmacao(monkeypatch) -> None:
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-teste-chave")
    assert nuvem.ativa({"usar_nuvem": False}) is False
    assert nuvem.ativa({}) is False


def test_desligada_sem_chave(monkeypatch) -> None:
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert nuvem.ativa(CFG) is False


def test_ligada_com_chave(monkeypatch) -> None:
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-teste-chave")
    assert nuvem.ativa(CFG) is True
    assert nuvem.ativa({"usar_nuvem": "sim"}) is True


def test_responde_pela_nvidia(monkeypatch) -> None:
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-teste-chave")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    visto: dict[str, object] = {}

    def falso_enviar(url, chave, payload, timeout):
        visto["url"] = url
        visto["chave"] = chave
        visto["payload"] = payload
        visto["timeout"] = timeout
        return {"choices": [{"message": {"content": "Pronto, senhor."}}]}

    with patch("voice.nuvem._enviar", side_effect=falso_enviar):
        texto, nome = nuvem.responder(
            [{"role": "user", "content": "Oi, minha chave é nvapi-abcdefghijk"}],
            CFG,
        )
    assert texto == "Pronto, senhor."
    assert nome == "nuvem-nvidia"
    assert visto["url"] == nuvem.NVIDIA_URL
    payload = visto["payload"]
    assert isinstance(payload, dict)
    assert payload["chat_template_kwargs"] == {"enable_thinking": False}
    assert "nvapi-abcdefghijk" not in payload["messages"][0]["content"]


def test_cai_no_openrouter_quando_nvidia_falha(monkeypatch) -> None:
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-teste-chave")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-teste-chave")
    urls: list[str] = []

    def falso_enviar(url, chave, payload, timeout):
        urls.append(url)
        if url == nuvem.NVIDIA_URL:
            return None
        return {"choices": [{"message": {"content": "Pelo reserva."}}]}

    with patch("voice.nuvem._enviar", side_effect=falso_enviar):
        texto, nome = nuvem.responder([{"role": "user", "content": "Oi"}], CFG)
    assert texto == "Pelo reserva."
    assert nome == "nuvem-openrouter"
    assert urls == [nuvem.NVIDIA_URL, nuvem.OPENROUTER_URL]


def test_extrai_lista_e_remove_pensamento() -> None:
    dados = {"choices": [{"message": {"content": [{"text": "<think>hmm</think>Olá, senhor."}]}}]}
    assert nuvem._extrair(dados) == "Olá, senhor."
    assert nuvem._extrair({}) is None
    assert nuvem._extrair({"choices": [{"message": {"content": "  "}}]}) is None


def test_enviar_nao_vaza_falha_de_rede() -> None:
    with patch("voice.nuvem.urllib.request.urlopen", side_effect=OSError("sem rede")):
        assert nuvem._enviar(nuvem.NVIDIA_URL, "chave", {}, 0.1) is None
