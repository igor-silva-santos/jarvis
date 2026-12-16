"""Revisão de transcrição suspeita."""

import urllib.error
from unittest.mock import patch

from voice import revisar_transcricao

CFG = {"modelo_leve": "qwen3.5:2b", "revisar_transcricao": True}


def test_precisa_revisao_detecta_moa() -> None:
    assert revisar_transcricao.precisa_revisao_llm("Quem procuram a Moa no Brasil")


def test_precisa_revisao_ignora_ola() -> None:
    assert not revisar_transcricao.precisa_revisao_llm("bom dia senhor")


def test_precisa_revisao_respeita_a_configuracao() -> None:
    with patch("voice.revisar_transcricao.carregar", return_value={"revisar_transcricao": False}):
        assert not revisar_transcricao.precisa_revisao_llm("Quem procuram a Moa no Brasil")


def test_precisa_revisao_ignora_frases_curtas() -> None:
    with patch("voice.revisar_transcricao.carregar", return_value=CFG):
        assert not revisar_transcricao.precisa_revisao_llm("a Moa")


def test_precisa_revisao_detecta_sinais_e_ignora_republica_proclamada() -> None:
    with patch("voice.revisar_transcricao.carregar", return_value=CFG):
        assert revisar_transcricao.precisa_revisao_llm("Quem procuram a Moa no Brasil")
        assert revisar_transcricao.precisa_revisao_llm("Republiquem isso para quem quiser")
        assert not revisar_transcricao.precisa_revisao_llm("República foi proclamada ontem")


def test_corrigir_com_ollama_devolve_o_texto_quando_a_chamada_falha() -> None:
    with patch("voice.revisar_transcricao.carregar", return_value=CFG):
        with patch("voice.revisar_transcricao._enviar", return_value=None):
            assert revisar_transcricao.corrigir_com_ollama("que hora são") == "que hora são"


def test_corrigir_com_ollama_ignora_resposta_vazia_ou_curta() -> None:
    with patch("voice.revisar_transcricao.carregar", return_value=CFG):
        with patch("voice.revisar_transcricao._enviar", return_value={"response": "  "}):
            assert revisar_transcricao.corrigir_com_ollama("que hora são") == "que hora são"
        with patch("voice.revisar_transcricao._enviar", return_value={"response": "ok"}):
            assert revisar_transcricao.corrigir_com_ollama("que hora são") == "que hora são"


def test_corrigir_com_ollama_limpa_prefixo_e_pega_a_primeira_linha() -> None:
    resposta = {"response": "Corrigida: Que horas são?\nExplicação: pergunta de hora."}
    with patch("voice.revisar_transcricao.carregar", return_value=CFG):
        with patch("voice.revisar_transcricao._enviar", return_value=resposta):
            assert revisar_transcricao.corrigir_com_ollama("que hora são") == "Que horas são?"


def test_corrigir_com_ollama_envia_modelo_leve_e_opcoes() -> None:
    with patch("voice.revisar_transcricao.carregar", return_value=CFG):
        with patch(
            "voice.revisar_transcricao._enviar", return_value={"response": "Que horas são?"}
        ) as enviar:
            revisar_transcricao.corrigir_com_ollama("que hora são")
    payload = enviar.call_args[0][0]
    assert payload["model"] == "qwen3.5:2b"
    assert payload["options"] == {"num_predict": 80, "temperature": 0.1}
    assert "que hora são" in payload["prompt"]


def test_enviar_devolve_o_json_decodificado() -> None:
    class Resposta:
        def read(self) -> bytes:
            return b'{"response": "ok"}'

        def __enter__(self):
            return self

        def __exit__(self, *args) -> bool:
            return False

    with patch("voice.revisar_transcricao.urllib.request.urlopen", return_value=Resposta()):
        assert revisar_transcricao._enviar({"model": "m"}) == {"response": "ok"}


def test_enviar_devolve_none_com_json_invalido() -> None:
    class Resposta:
        def read(self) -> bytes:
            return b"nao e json"

        def __enter__(self):
            return self

        def __exit__(self, *args) -> bool:
            return False

    with patch("voice.revisar_transcricao.urllib.request.urlopen", return_value=Resposta()):
        assert revisar_transcricao._enviar({"model": "m"}) is None


def test_enviar_devolve_none_quando_a_requisicao_falha() -> None:
    with patch(
        "voice.revisar_transcricao.urllib.request.urlopen",
        side_effect=urllib.error.URLError("fora do ar"),
    ):
        assert revisar_transcricao._enviar({"model": "m"}) is None
