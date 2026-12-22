"""Testes da redação de segredos antes da nuvem."""

from voice import redigir


def test_esconde_chave_nvidia_e_openrouter() -> None:
    texto = "chave nvapi-abcdefghijk e sk-or-abcdefghijk"
    limpo = redigir.texto(texto)
    assert "nvapi-" not in limpo
    assert "sk-or-" not in limpo
    assert redigir.OCULTO in limpo


def test_esconde_valor_de_variavel_de_ambiente(monkeypatch) -> None:
    monkeypatch.setenv("NVIDIA_API_KEY", "segredo-super-longo")
    limpo = redigir.texto("use segredo-super-longo agora")
    assert "segredo-super-longo" not in limpo
    assert redigir.OCULTO in limpo


def test_esconde_cartao_valido_e_mantem_numero_comum() -> None:
    assert redigir.OCULTO in redigir.texto("cartao 4111 1111 1111 1111")
    assert "1234 5678 9012" in redigir.texto("pedido 1234 5678 9012")


def test_esconde_senha_rotulada_e_codigo() -> None:
    limpo = redigir.texto("senha: abc123 codigo 445566")
    assert "abc123" not in limpo
    assert "445566" not in limpo


def test_mensagens_redigem_so_o_conteudo() -> None:
    saida = redigir.mensagens([{"role": "user", "content": "token: ghp_" + ("a" * 24)}])
    assert saida[0]["role"] == "user"
    assert "ghp_" not in saida[0]["content"]


def test_texto_vazio_permanece_vazio() -> None:
    assert redigir.texto("") == ""
