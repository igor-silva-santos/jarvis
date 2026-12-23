"""Testes do catálogo de ferramentas do agente."""

from voice import ferramentas, ollama_runtime


def test_agente_disponibiliza_ferramentas_por_intencao() -> None:
    nomes = {item["function"]["name"] for item in ferramentas.TOOLS}
    assert nomes == {
        "find_application",
        "open_application",
        "list_open_programs",
        "search_web",
        "control_media",
        "get_current_media",
        "get_weather",
        "control_home",
        "get_clock",
    }


def test_argumentos_tool_aceita_objeto_e_json() -> None:
    assert ferramentas.argumentos_tool({"city": "Taquarituba"}) == {"city": "Taquarituba"}
    assert ferramentas.argumentos_tool('{"city":"Taquarituba"}') == {"city": "Taquarituba"}


def test_ferramenta_controla_midia_por_decisao_do_modelo(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(
        "voice.ferramentas.controle_pc.controlar_midia",
        lambda acao: chamadas.append(acao) or "Faixa avançada.",
    )
    resultado = ferramentas.executar("control_media", {"action": "next"})
    assert chamadas == ["next"]
    assert resultado == "Faixa avançada."


def test_ferramenta_consulta_faixa_atual(monkeypatch) -> None:
    monkeypatch.setattr(
        "voice.ferramentas.midia_windows.faixa_atual",
        lambda: "Está tocando: Song por Artist, senhor.",
    )
    assert ferramentas.executar("get_current_media", {}) == (
        "Está tocando: Song por Artist, senhor."
    )


def test_runtime_ollama_informa_versao_e_modelo_sem_reiniciar(monkeypatch) -> None:
    monkeypatch.setattr(ollama_runtime, "_versao", lambda: "0.40.22")
    monkeypatch.setattr(
        ollama_runtime,
        "_get",
        lambda caminho: {"models": [{"name": "qwen3.5:4b"}]} if caminho == "/api/tags" else {},
    )
    assert "Ollama 0.40.22 pronto" in ollama_runtime.preparar("qwen3.5:4b")


def test_runtime_ollama_inicia_servidor_se_a_api_nao_responde(monkeypatch, tmp_path) -> None:
    versoes = iter([None, "0.40.24"])
    iniciados = []
    monkeypatch.setattr(ollama_runtime, "_versao", lambda: next(versoes))
    monkeypatch.setattr(ollama_runtime, "_executavel", lambda: tmp_path / "ollama.exe")
    monkeypatch.setattr(ollama_runtime, "_iniciar", lambda caminho: iniciados.append(caminho))
    monkeypatch.setattr(ollama_runtime.time, "sleep", lambda _segundos: None)
    monkeypatch.setattr(
        ollama_runtime, "_get", lambda _caminho: {"models": [{"name": "qwen3.5:4b"}]}
    )
    assert "Ollama 0.40.24 pronto" in ollama_runtime.preparar("qwen3.5:4b")
    assert iniciados == [tmp_path / "ollama.exe"]
