"""Ciclo do agente com ferramentas, sem microfone nem GPU."""

from voice import agente_ferramentas, ferramentas, plano_ferramenta


def test_catalogo_tem_ferramentas_do_pc_e_da_casa() -> None:
    nomes = {item["function"]["name"] for item in ferramentas.TOOLS}
    assert "open_application" in nomes
    assert "find_application" in nomes
    assert "list_open_programs" in nomes
    assert "search_web" in nomes
    assert "control_home" in nomes


def test_json_do_modelo_vira_chamada_de_ferramenta() -> None:
    chamadas = plano_ferramenta.extrair_chamadas(
        '{"ferramenta":"open_application","argumentos":{"target":"epic games"}}'
    )
    assert chamadas[0]["function"]["name"] == "open_application"
    assert chamadas[0]["function"]["arguments"]["target"] == "epic games"


def test_agente_executa_json_quando_nao_ha_tool_calls(monkeypatch) -> None:
    respostas = [
        {
            "message": {
                "role": "assistant",
                "content": '{"ferramenta":"list_open_programs","argumentos":{}}',
            }
        },
        {"message": {"role": "assistant", "content": "Há três programas abertos, senhor."}},
    ]

    def enviar(_url, _payload, _timeout):
        return respostas.pop(0)

    monkeypatch.setattr(ferramentas, "executar", lambda nome, _args: f"lista via {nome}")
    texto, ok = agente_ferramentas.responder_com_ferramentas(
        [{"role": "system", "content": "s"}, {"role": "user", "content": "quantos programas?"}],
        "qwen3.5:4b",
        1.0,
        enviar=enviar,
        url="http:// local",
    )
    assert ok is True
    assert texto == "Há três programas abertos, senhor."


def test_agente_repete_quando_o_modelo_recusa_sem_inspecionar(monkeypatch) -> None:
    respostas = [
        {
            "message": {
                "role": "assistant",
                "content": "Receio não dispor dessa informação, senhor.",
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": '{"ferramenta":"find_application","argumentos":{"query":"epic"}}',
            }
        },
        {"message": {"role": "assistant", "content": "Encontrei o Epic Games, senhor."}},
    ]
    vistos: list[str] = []

    def enviar(_url, payload, _timeout):
        vistos.append(str(payload["messages"][-1]["content"]))
        return respostas.pop(0)

    monkeypatch.setattr(ferramentas, "executar", lambda _n, _a: "Programas parecidos: Epic Games.")
    texto, ok = agente_ferramentas.responder_com_ferramentas(
        [{"role": "system", "content": "s"}, {"role": "user", "content": "tem epic?"}],
        "qwen3.5:4b",
        1.0,
        enviar=enviar,
        url="http://local",
    )
    assert ok is True
    assert "Epic" in (texto or "")
    assert any("JSON" in item for item in vistos)


def test_open_application_usa_resolvedor_generico(monkeypatch) -> None:
    monkeypatch.setattr(
        "voice.ferramentas.controle_pc.abrir_aplicativo",
        lambda alvo: f"Abrindo {alvo}, senhor.",
    )
    resultado = ferramentas.executar(
        "open_application", {"target": "pra mim o programa da Epic Games"}
    )
    assert "Epic Games" in resultado


def test_list_open_programs_consulta_janelas(monkeypatch) -> None:
    monkeypatch.setattr(
        "voice.ferramentas.programas_abertos.frase_programas_abertos",
        lambda: "Há 2 programas abertos, senhor. Alguns: Chrome, Cursor.",
    )
    texto = ferramentas.executar("list_open_programs", {})
    assert "2 programas" in texto
