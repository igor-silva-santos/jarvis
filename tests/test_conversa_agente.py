"""Rota da conversa: nuvem, agente com ferramentas e reserva local."""

from unittest.mock import patch

from voice import conversa

CFG = {
    "modelo": "qwen3.5:4b",
    "modelo_leve": "qwen3.5:2b",
    "segundos_antes_leve": 45,
    "segundos_modelo_leve": 120,
    "segundos_openjarvis": 25,
    "preferir_openjarvis": False,
}


def test_responder_usa_nuvem_antes_do_ollama() -> None:
    cfg = {**CFG, "usar_nuvem": True}
    with patch("voice.conversa.carregar", return_value=cfg):
        with patch("voice.conversa.nuvem.ativa", return_value=True):
            with patch(
                "voice.conversa.nuvem.responder",
                return_value=("Da nuvem, senhor.", "nuvem-nvidia"),
            ):
                with patch("voice.conversa._tentar_modelo") as local:
                    texto, diag, modelo, caiu = conversa.responder("oi", [])
    assert (texto, diag, modelo, caiu) == ("Da nuvem, senhor.", "", "nuvem-nvidia", False)
    local.assert_not_called()


def test_responder_usa_agente_com_ferramentas_quando_ollama_esta_no_ar() -> None:
    cfg = {**CFG, "usar_nuvem": False}
    with patch("voice.conversa.carregar", return_value=cfg):
        with patch("voice.conversa.nuvem.ativa", return_value=False):
            with patch("voice.conversa._servico_ok", return_value=True):
                with patch(
                    "voice.conversa._responder_com_ferramentas",
                    return_value=("Abri o Epic Games, senhor.", True),
                ):
                    texto, diag, modelo, caiu = conversa.responder("abre a epic", [])
    assert texto == "Abri o Epic Games, senhor."
    assert "ferramentas" in modelo
    assert caiu is False
    assert diag == ""


def test_responder_cai_no_ollama_quando_a_nuvem_falha() -> None:
    cfg = {**CFG, "usar_nuvem": True}
    with patch("voice.conversa.carregar", return_value=cfg):
        with patch("voice.conversa.nuvem.ativa", return_value=True):
            with patch("voice.conversa.nuvem.responder", return_value=(None, "")):
                with patch("voice.conversa._sessao_modelo", "qwen3.5:4b"):
                    with patch(
                        "voice.conversa._responder_com_ferramentas", return_value=(None, False)
                    ):
                        with patch("voice.conversa._tentar_modelo", return_value="Do Ollama."):
                            texto, diag, modelo, caiu = conversa.responder("oi", [])
    assert (texto, diag, modelo, caiu) == ("Do Ollama.", "", "qwen3.5:4b", False)
