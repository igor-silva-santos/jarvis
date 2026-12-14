"""Testes da conversa com APIs locais (sem rede real)."""

from unittest.mock import patch

from voice import conversa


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
