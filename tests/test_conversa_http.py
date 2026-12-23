"""Falhas HTTP da conversa local."""

import urllib.error
from unittest.mock import patch

from voice import conversa


def test_servico_ok_devolve_falso_quando_a_conexao_falha() -> None:
    alvo = "voice.conversa.urllib.request.urlopen"
    with patch(alvo, side_effect=urllib.error.URLError("fora do ar")):
        assert conversa._servico_ok("http://127.0.0.1:1/health") is False
