"""Cidade do clima: o Whisper erra Taquarituba e a ferramenta aceita o nome."""

from voice import clima, ferramentas


def test_alias_taquacetuba_vira_taquarituba() -> None:
    assert clima.nome_cidade("taquacetuba") == "Taquarituba"
    assert clima.nome_cidade("Taquarituba") == "Taquarituba"
    cidade = clima._extrair_cidade("veja o clima de taquacetuba")
    assert cidade == "Taquarituba"


def test_ferramenta_de_clima_aceita_variante_do_whisper(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr(
        clima, "responder", lambda pedido: visto.append(pedido) or "Clima ok."
    )
    resultado = ferramentas.executar("get_weather", {"city": "taquacetuba"})
    assert resultado == "Clima ok."
    assert visto == ["clima em Taquarituba"]
