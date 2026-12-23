"""Testes da conversa com APIs locais (sem rede real)."""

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
    assert conversa._limpar_para_fala("À suas ordens, senhor.") == "Às suas ordens, senhor."


@patch("voice.conversa._responder_com_ferramentas", return_value=(None, False))
def test_responder_prefere_openjarvis_quando_no_ar(_agente) -> None:
    historico: list[dict[str, str]] = []
    cfg = {**CFG, "preferir_openjarvis": True}
    with patch("voice.conversa.carregar", return_value=cfg):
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


def test_agente_local_executa_ferramenta_e_devolve_o_resultado_ao_modelo() -> None:
    respostas = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "control_media",
                            "arguments": {"action": "next"},
                        }
                    }
                ],
            }
        },
        {"message": {"role": "assistant", "content": "Avançando, senhor."}},
    ]
    requisicoes = []

    def enviar(url, payload, timeout):
        requisicoes.append(payload)
        return respostas.pop(0)

    with patch("voice.conversa._enviar_json", side_effect=enviar):
        with patch("voice.ferramentas.executar", return_value="Faixa avançada.") as executar:
            texto, respondeu = conversa._responder_com_ferramentas(
                [{"role": "system", "content": "s"}, {"role": "user", "content": "próxima música"}],
                "qwen3.5:4b",
                2.0,
            )

    assert (texto, respondeu) == ("Avançando, senhor.", True)
    executar.assert_called_once_with("control_media", {"action": "next"})
    assert requisicoes[1]["messages"][-1] == {
        "role": "tool",
        "tool_name": "control_media",
        "content": "Faixa avançada.",
    }


def test_agente_local_nao_faz_fallback_se_ollama_foi_abaixo_depois_da_ferramenta() -> None:
    respostas = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {"function": {"name": "control_media", "arguments": {"action": "next"}}}
                ],
            }
        },
        None,
    ]
    with patch("voice.conversa._enviar_json", side_effect=respostas):
        with patch("voice.ferramentas.executar", return_value="Faixa avançada."):
            texto, respondeu = conversa._responder_com_ferramentas([], "qwen3.5:4b", 1.0)
    assert texto is None
    assert respondeu is True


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


@patch("voice.conversa._responder_com_ferramentas", return_value=(None, False))
def test_responder_avisa_quando_ollama_responde_mas_modelos_estouram(_agente) -> None:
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
    assert "Ollama não respondeu" in diag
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


def test_mensagens_incluem_data_na_pergunta_de_data() -> None:
    corpo = conversa.mensagens([], "Que dia é hoje?")
    assert "Data de hoje no Windows" in corpo[-1]["content"]
    assert "Responda só a data" in corpo[-1]["content"]


def test_aquecer_modelo_prefere_o_principal() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._aquecer_um", return_value=True) as aquecer:
            ok, modelo = conversa.aquecer_modelo()
    assert ok is True
    assert modelo == "qwen3.5:4b"
    assert conversa._sessao_modelo == "qwen3.5:4b"
    aquecer.assert_called_once_with("qwen3.5:4b", 45)


def test_aquecer_um_monta_o_payload() -> None:
    with patch("voice.conversa._enviar_json", return_value={"response": "pronto"}) as enviar:
        assert conversa._aquecer_um("qwen3.5:4b", 10) is True
    url, payload, timeout = enviar.call_args[0]
    assert url == conversa.OLLAMA_GENERATE
    assert payload["model"] == "qwen3.5:4b"
    assert payload["keep_alive"] == "30m"
    assert payload["options"] == {"num_predict": 6, "temperature": 0}
    assert timeout == 10


def test_aquecer_um_falha_sem_resposta() -> None:
    with patch("voice.conversa._enviar_json", return_value=None):
        assert conversa._aquecer_um("qwen3.5:4b", 10) is False


def test_responder_com_modelo_principal_aquecido() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._servico_ok", return_value=False):
            with patch("voice.conversa._sessao_modelo", "qwen3.5:4b"):
                with patch("voice.conversa._tentar_modelo", return_value="do principal"):
                    texto, diag, modelo, caiu = conversa.responder("oi", [])
    assert (texto, diag, modelo, caiu) == ("do principal", "", "qwen3.5:4b", False)


def test_responder_sem_aquecimento_tenta_o_principal_antes() -> None:
    with patch("voice.conversa.carregar", return_value=CFG):
        with patch("voice.conversa._servico_ok", return_value=False):
            with patch("voice.conversa._sessao_modelo", None):
                with patch(
                    "voice.conversa._tentar_modelo", return_value="primeira resposta"
                ) as tentar:
                    texto, diag, modelo, caiu = conversa.responder("oi", [])
    assert (texto, diag, modelo, caiu) == ("primeira resposta", "", "qwen3.5:4b", False)
    assert tentar.call_args[0][1] == "qwen3.5:4b"


def test_postar_openai_compat_usa_o_endpoint_openai() -> None:
    resposta = {"choices": [{"message": {"content": "oi"}}]}
    with patch("voice.conversa._enviar_json", return_value=resposta) as enviar:
        assert conversa._postar_openai_compat([], "m", 1.0) == "oi"
    assert enviar.call_args[0][0] == conversa.OLLAMA_OPENAI


def test_enviar_json_devolve_o_corpo_decodificado() -> None:
    class RespostaFalsa:
        def read(self) -> bytes:
            return b'{"ok": true}'

        def __enter__(self):
            return self

        def __exit__(self, *args) -> bool:
            return False

    with patch("voice.conversa.urllib.request.urlopen", return_value=RespostaFalsa()):
        assert conversa._enviar_json("http://127.0.0.1:1/x", {"a": 1}, 0.1) == {"ok": True}


def test_servico_ok_confere_o_status() -> None:
    class RespostaFalsa:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args) -> bool:
            return False

    with patch("voice.conversa.urllib.request.urlopen", return_value=RespostaFalsa()):
        assert conversa._servico_ok("http://127.0.0.1:1/health") is True
