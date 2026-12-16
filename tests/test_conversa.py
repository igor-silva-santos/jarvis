"""Testes da conversa com APIs locais (sem rede real)."""

import urllib.error
from unittest.mock import patch

from voice import conversa

CFG = {
    "modelo": "qwen3.5:4b",
    "modelo_leve": "qwen3.5:2b",
    "segundos_antes_leve": 45,
    "segundos_modelo_leve": 120,
    "segundos_openjarvis": 25,
    "preferir_openjarvis": True,
}


def test_anexar_troca_mantem_so_seis_pares() -> None:
    historico: list[dict[str, str]] = []
    for indice in range(8):
        historico = conversa.anexar_troca(historico, f"p{indice}", f"r{indice}")
    assert len(historico) == 12
    assert historico[0]["content"] == "p2"


def test_limpar_para_fala_remove_markdown() -> None:
    assert conversa._limpar_para_fala("**Olá**, senhor.") == "Olá, senhor."


def test_responder_prefere_openjarvis_quando_no_ar() -> None:
    historico: list[dict[str, str]] = []
    with patch("voice.conversa._servico_ok", return_value=True):
        with patch(
            "voice.conversa._postar_openai",
            return_value="À sua disposição, senhor.",
        ):
            texto, diag, modelo, caiu = conversa.responder("Teste?", historico)
    assert texto == "À sua disposição, senhor."
    assert modelo == "openjarvis"
    assert caiu is False


def test_responder_cai_no_modelo_leve() -> None:
    historico: list[dict[str, str]] = []
    chamadas: list[str] = []

    def falso_enviar(url: str, payload, timeout: float):
        modelo = payload.get("model", "")
        chamadas.append(modelo)
        if modelo.endswith("4b"):
            return None
        if "/api/generate" in url:
            return {"response": "Sim, senhor."}
        return {"choices": [{"message": {"content": "Sim, senhor."}}]}

    with patch("voice.conversa._servico_ok", return_value=False):
        with patch("voice.conversa._enviar_json", side_effect=falso_enviar):
            texto, diag, modelo, caiu = conversa.responder("Está funcionando?", historico)
    assert texto == "Sim, senhor."
    assert diag == ""
    assert modelo.endswith("2b")
    assert caiu is True
    assert chamadas[0].endswith("4b")


def test_preferir_openjarvis_aceita_texto_e_padrao() -> None:
    assert conversa._preferir_openjarvis({"preferir_openjarvis": True})
    assert conversa._preferir_openjarvis({"preferir_openjarvis": "sim"})
    assert conversa._preferir_openjarvis({"preferir_openjarvis": "TRUE"})
    assert not conversa._preferir_openjarvis({"preferir_openjarvis": "não"})
    assert conversa._preferir_openjarvis({})


def test_extrair_openai_lida_com_respostas_vazias() -> None:
    assert conversa._extrair_openai({}) is None
    assert conversa._extrair_openai({"choices": []}) is None
    assert conversa._extrair_openai({"choices": [{"message": {"content": "  "}}]}) is None
    assert conversa._extrair_openai({"choices": [{"message": {"content": " Olá "}}]}) == "Olá"


def test_prompt_de_mensagens_marca_os_papeis() -> None:
    prompt = conversa._prompt_de_mensagens(
        [
            {"role": "system", "content": "s"},
            {"role": "user", "content": "u"},
            {"role": "assistant", "content": "a"},
        ]
    )
    assert prompt == "Instruções: s\nUsuário: u\nAssistente: a\nAssistente:"


def test_payload_limita_mais_tokens_no_modelo_maior() -> None:
    mensagens = [{"role": "user", "content": "oi"}]
    assert conversa._payload(mensagens, "qwen3.5:2b")["options"]["num_predict"] == 100
    assert conversa._payload(mensagens, "qwen3.5:4b")["options"]["num_predict"] == 120


def test_postar_ollama_generate_extrai_resposta() -> None:
    with patch("voice.conversa._enviar_json", return_value={"response": " Pronto. "}):
        assert conversa._postar_ollama_generate([], "m", 1.0) == "Pronto."
    with patch("voice.conversa._enviar_json", return_value=None):
        assert conversa._postar_ollama_generate([], "m", 1.0) is None


def test_postar_ollama_chat_extrai_resposta() -> None:
    with patch("voice.conversa._enviar_json", return_value={"message": {"content": " Sim. "}}):
        assert conversa._postar_ollama_chat([], "m", 1.0) == "Sim."
    with patch("voice.conversa._enviar_json", return_value={"message": {}}):
        assert conversa._postar_ollama_chat([], "m", 1.0) is None


def test_tentar_modelo_usa_o_proximo_formato_quando_o_anterior_falha() -> None:
    with patch("voice.conversa._postar_ollama_generate", return_value=None):
        with patch("voice.conversa._postar_ollama_chat", return_value="do chat"):
            assert conversa._tentar_modelo([], "m", 1.0) == "do chat"


def test_responder_usa_o_modelo_leve_quando_ja_aquecido() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._servico_ok", return_value=False):
            with patch("voice.conversa._sessao_modelo", "qwen3.5:2b"):
                with patch("voice.conversa._tentar_modelo", return_value="rápido") as tentar:
                    texto, diag, modelo, caiu = conversa.responder("oi", [])
    assert (texto, diag, modelo, caiu) == ("rápido", "", "qwen3.5:2b", False)
    tentar.assert_called_once()


def test_responder_avisa_quando_ollama_responde_mas_modelos_estouram() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._servico_ok", return_value=True):
            with patch("voice.conversa._sessao_modelo", None):
                with patch("voice.conversa._postar_openai", return_value=None):
                    with patch("voice.conversa._tentar_modelo", return_value=None):
                        texto, diag, modelo, caiu = conversa.responder("oi", [])
    assert texto is None
    assert "Ollama está no ar" in diag
    assert caiu is True


def test_responder_avisa_quando_ollama_nao_responde() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._servico_ok", return_value=False):
            with patch("voice.conversa._sessao_modelo", None):
                with patch("voice.conversa._tentar_modelo", return_value=None):
                    texto, diag, modelo, caiu = conversa.responder("oi", [])
    assert texto is None
    assert "Ollama não está respondendo" in diag
    assert modelo == "qwen3.5:4b"
    assert caiu is False


def test_aquecer_modelo_cai_no_leve() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._aquecer_um", side_effect=[False, True]):
            ok, modelo = conversa.aquecer_modelo()
    assert ok is True
    assert modelo == "qwen3.5:2b"
    assert conversa._sessao_modelo == "qwen3.5:2b"


def test_aquecer_modelo_falha_nos_dois_modelos() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._aquecer_um", return_value=False):
            ok, modelo = conversa.aquecer_modelo()
    assert ok is False
    assert modelo == "qwen3.5:4b"
    assert conversa._sessao_modelo is None


def test_enviar_json_devolve_none_quando_a_requisicao_falha() -> None:
    with patch("voice.conversa.urllib.request.urlopen", side_effect=OSError("sem rede")):
        assert conversa._enviar_json("http://127.0.0.1:1/x", {}, 0.1) is None


def test_servico_ok_devolve_falso_quando_a_conexao_falha() -> None:
    with patch(
        "voice.conversa.urllib.request.urlopen",
        side_effect=urllib.error.URLError("fora do ar"),
    ):
        assert conversa._servico_ok("http://127.0.0.1:1/health") is False
