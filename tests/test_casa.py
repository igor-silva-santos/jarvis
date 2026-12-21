"""Cliente do Home Assistant com HTTP falso."""

import json

from voice import casa


class _Resposta:
    def __init__(self, corpo: bytes, status: int = 200) -> None:
        self._corpo = corpo
        self.status = status

    def read(self) -> bytes:
        return self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        return None


def test_fala_da_resposta_le_o_plain() -> None:
    dados = {"response": {"speech": {"plain": {"speech": "Luz da sala ligada."}}}}
    assert casa.fala_da_resposta(dados) == "Luz da sala ligada."
    assert casa.fala_da_resposta({}) is None


def test_sem_token_nao_chama_a_rede(monkeypatch) -> None:
    monkeypatch.setattr(casa, "token", lambda: "")
    fala, diagnostico = casa.processar("liga a luz")
    assert fala is None
    assert "JARVIS_HA_TOKEN" in diagnostico


def test_casa_desligada(monkeypatch) -> None:
    monkeypatch.setattr(casa, "carregar", lambda: {"ativo": False})
    fala, diagnostico = casa.processar("liga a luz")
    assert fala is None
    assert "desligado" in diagnostico


def test_api_fora_do_ar(monkeypatch) -> None:
    monkeypatch.setattr(casa, "token", lambda: "segredo")
    monkeypatch.setattr(casa, "api_no_ar", lambda timeout=1.5: False)
    fala, diagnostico = casa.processar("liga a luz")
    assert fala is None
    assert "não está respondendo" in diagnostico


def test_processar_devolve_a_fala(monkeypatch) -> None:
    monkeypatch.setattr(casa, "token", lambda: "segredo")
    monkeypatch.setattr(casa, "api_no_ar", lambda timeout=1.5: True)
    monkeypatch.setattr(
        casa,
        "carregar",
        lambda: {
            "ativo": True,
            "url": "http://127.0.0.1:8123",
            "idioma": "pt-BR",
            "timeout_segundos": 8,
        },
    )
    corpo = json.dumps({"response": {"speech": {"plain": {"speech": "Pronto, senhor."}}}}).encode()

    def falso(pedido, timeout=8):
        assert pedido.get_header("Authorization") == "Bearer segredo"
        assert b"liga a luz" in pedido.data
        return _Resposta(corpo)

    monkeypatch.setattr(casa.urllib.request, "urlopen", falso)
    fala, diagnostico = casa.processar("liga a luz")
    assert fala == "Pronto, senhor."
    assert diagnostico == ""


def test_api_no_ar_sem_token(monkeypatch) -> None:
    monkeypatch.setattr(casa, "token", lambda: "")
    assert casa.api_no_ar() is False


def test_api_no_ar_com_sucesso(monkeypatch) -> None:
    monkeypatch.setattr(casa, "token", lambda: "segredo")
    monkeypatch.setattr(
        casa.urllib.request,
        "urlopen",
        lambda pedido, timeout=1.5: _Resposta(b'{"message":"API running."}'),
    )
    assert casa.api_no_ar() is True


def test_processar_falha_de_rede(monkeypatch) -> None:
    monkeypatch.setattr(casa, "token", lambda: "segredo")
    monkeypatch.setattr(casa, "api_no_ar", lambda timeout=1.5: True)

    def estoura(pedido, timeout=8):
        raise TimeoutError("lento")

    monkeypatch.setattr(casa.urllib.request, "urlopen", estoura)
    fala, diagnostico = casa.processar("liga a luz")
    assert fala is None
    assert "Não consegui" in diagnostico
