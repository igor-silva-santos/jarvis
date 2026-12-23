"""Testes do loop de escuta (sem microfone nem modelos)."""

from pathlib import Path

import numpy as np

from voice import briefing_fala, escutar


def test_normalizar_remove_pontuacao() -> None:
    assert escutar.normalizar("Bom dia, senhor!") == "bom dia senhor"


def test_detecta_bom_dia_variacoes() -> None:
    assert escutar.pede_bom_dia("bom dia senhor")
    assert escutar.pede_bom_dia("eai bomdia")


def test_para_interrompe(monkeypatch) -> None:
    chamadas: list[str] = []

    def registrar(*args, **kwargs):
        chamadas.append("parar")

    monkeypatch.setattr(escutar.falar, "interromper", registrar)
    historico = escutar.processar_fala("para", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert historico == []
    assert chamadas == ["parar"]


def test_bom_dia_usa_cache(tmp_path: Path, monkeypatch) -> None:
    falado: list[str] = []
    cache = tmp_path / "cache"
    arquivo = cache / "briefing-2099-01-01.txt"
    cache.mkdir()
    arquivo.write_text("Briefing do dia.", encoding="utf-8")

    monkeypatch.setattr(briefing_fala, "arquivo_briefing_hoje", lambda: arquivo)
    monkeypatch.setattr(
        escutar.falar,
        "falar",
        lambda texto, **kwargs: falado.append(texto),
    )
    escutar.processar_fala("bom dia", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert falado == ["Briefing do dia."]


def test_processar_audio_com_transcricao_mockada(monkeypatch) -> None:
    monkeypatch.setattr(escutar.ouvir, "diagnosticar", lambda _audio: None)
    monkeypatch.setattr(escutar.ouvir, "transcrever", lambda audio: "qual a hora")
    monkeypatch.setattr(
        escutar,
        "responder_pergunta",
        lambda pergunta, historico, **_: [{"role": "user", "content": pergunta}],
    )
    historico = escutar.processar_audio(np.zeros(8, dtype=np.float32), [])
    assert historico[0]["content"] == "qual a hora"


def test_e_ai_vai_ao_agente(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *a, **k: None)
    monkeypatch.setattr(escutar, "legenda", lambda *_a: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda pergunta, historico: (
            visto.append(pergunta) or ("Às suas ordens, senhor.", "", "agente", False)
        ),
    )
    escutar.processar_fala("E aí E aí", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert visto == ["E aí E aí"]


def test_hora_vai_ao_agente_quando_o_modelo_responde(monkeypatch) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda f: avisos.append(f))
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *a, **k: None)
    monkeypatch.setattr(escutar, "legenda", lambda *_a: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda p, h: ("São quinze e nove, senhor.", "", "qwen3.5:4b + ferramentas", False),
    )
    escutar.responder_pergunta(
        "que horas são",
        [],
        tempo_ouvir=0.5,
        inicio_total=0.0,
    )
    assert avisos == []


def test_pergunta_livre_nao_fala_um_momento_antes(monkeypatch) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda f: avisos.append(f))
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *a, **k: None)
    monkeypatch.setattr(escutar, "legenda", lambda *_a: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda p, h: ("Resposta.", None, "qwen3.5:2b", False),
    )
    escutar.responder_pergunta(
        "explique buracos negros",
        [],
        tempo_ouvir=0.5,
        inicio_total=0.0,
    )
    assert avisos == []


def test_falar_com_metricas_mede_o_tempo(monkeypatch) -> None:
    metricas = []
    monkeypatch.setattr(escutar.falar, "falar", lambda texto, **kwargs: None)
    monkeypatch.setattr(
        escutar,
        "mostrar_metricas",
        lambda ia, voz, ouvir, total: metricas.append((ia, voz, ouvir, total)),
    )
    escutar._falar_com_metricas("Bom dia.", tempo_ouvir=1.0, inicio_total=0.0, tempo_ia=2.0)
    ia, voz, ouvir, total = metricas[0]
    assert (ia, ouvir) == (2.0, 1.0)
    assert voz >= 0
    assert total >= 0


def test_responder_pergunta_sem_resposta_fala_o_diagnostico(monkeypatch) -> None:
    legenda = []
    falado = []
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda frase: None)
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda origem, texto: legenda.append(texto))
    monkeypatch.setattr(
        escutar, "_falar_com_metricas", lambda texto, **kwargs: falado.append(texto)
    )
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda p, h: (None, "O Ollama não está respondendo.", "qwen3.5:4b", False),
    )
    historico = escutar.responder_pergunta(
        "explique buracos negros", [], tempo_ouvir=0.0, inicio_total=0.0
    )
    assert historico == []
    assert legenda[-1] == "O Ollama não está respondendo."
    assert falado[-1] == "O Ollama não está respondendo."


def test_processar_audio_vazio_nao_transcreve(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(escutar.ouvir, "transcrever", lambda audio: chamadas.append(1) or "oi")
    historico = [{"role": "user", "content": "oi"}]
    assert escutar.processar_audio(np.zeros(0, dtype=np.float32), historico) is historico
    assert chamadas == []


def test_processar_audio_sem_texto_devolve_o_historico(monkeypatch, capsys) -> None:
    monkeypatch.setattr(escutar.ouvir, "diagnosticar", lambda audio: None)
    monkeypatch.setattr(escutar.ouvir, "transcrever", lambda audio: "")
    historico = [{"role": "user", "content": "oi"}]
    assert escutar.processar_audio(np.zeros(8, dtype=np.float32), historico) is historico
    assert "(nada reconhecido)" in capsys.readouterr().out


def test_gravar_uma_vez_chama_o_gravador_automatico(monkeypatch) -> None:
    monkeypatch.setattr(escutar.ouvir, "gravar_automatico", lambda: "audio")
    assert escutar.gravar_uma_vez() == "audio"


def test_pede_parar_exige_a_frase_exata() -> None:
    assert escutar.pede_parar("cancelar")
    assert escutar.pede_parar("chega")
    assert escutar.pede_parar("jarvis para")
    assert not escutar.pede_parar("para agora")


def test_pede_bom_dia_nao_dispara_em_outras_frases() -> None:
    assert not escutar.pede_bom_dia("pela manhã")


def test_texto_ajuda_gravacao_fixo_e_silencio(monkeypatch) -> None:
    from voice import loop_voz

    monkeypatch.setattr(
        loop_voz, "carregar_audio", lambda: {"modo_gravacao": "fixo", "segundos_gravacao": 7}
    )
    assert "até 7 s" in escutar._texto_ajuda_gravacao()
    monkeypatch.setattr(
        loop_voz,
        "carregar_audio",
        lambda: {
            "modo_gravacao": "silencio",
            "gravacao_silencio_segundos": 1.5,
            "gravacao_max_segundos": 28,
        },
    )
    texto = escutar._texto_ajuda_gravacao()
    assert "1.5 s depois" in texto
    assert "máx. 28 s por fala" in texto


def test_processar_fala_vazio_devolve_o_mesmo_historico() -> None:
    historico = [{"role": "user", "content": "oi"}]
    assert escutar.processar_fala("   ", historico, tempo_ouvir=0.0, inicio_total=0.0) is historico


def test_processar_audio_usa_a_transcricao_revisada(monkeypatch) -> None:
    falado: list[str] = []
    monkeypatch.setattr(escutar.ouvir, "diagnosticar", lambda _audio: None)
    monkeypatch.setattr(escutar.ouvir, "transcrever", lambda audio: "quem procuram a moa")
    monkeypatch.setattr(escutar.corrigir_transcricao, "aplicar", lambda t: (t, None))
    monkeypatch.setattr(escutar.revisar_transcricao, "precisa_revisao_llm", lambda t: True)
    monkeypatch.setattr(
        escutar.revisar_transcricao, "corrigir_com_ollama", lambda t: "texto revisado"
    )
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(
        escutar, "processar_fala", lambda texto, hist, **_: falado.append(texto) or hist
    )
    escutar.processar_audio(np.zeros(8, dtype=np.float32), [])
    assert falado == ["texto revisado"]


def test_falar_aguarde_curto_fala_em_voz_rapida(monkeypatch) -> None:
    vistos = []
    monkeypatch.setattr(
        escutar.falar, "falar", lambda texto, **kwargs: vistos.append((texto, kwargs))
    )
    escutar._falar_aguarde_curto("um instante")
    assert vistos == [("um instante", {"rapido": True})]


def test_responder_registra_quando_cai_no_modelo_leve(monkeypatch, capsys) -> None:
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *a, **k: None)
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda p, h: ("Resposta.", "", "qwen3.5:2b", True),
    )
    escutar.responder_pergunta("explique", [], tempo_ouvir=0.5, inicio_total=0.0)
    assert "modelo leve" in capsys.readouterr().out


def test_pergunta_combinada_nao_descarta_horario(monkeypatch) -> None:
    falado = []
    pergunta = "que horas são que dia e hoje e ve para mim o clima de taquacetuba"
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda _frase: None)
    monkeypatch.setattr(
        escutar, "_falar_com_metricas", lambda texto, **kwargs: falado.append(texto)
    )
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda *_args: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda _pergunta, _historico: (
            "São dezesseis horas. Hoje é quarta. Em Taquarituba está nublado.",
            "",
            "agente",
            False,
        ),
    )

    escutar.responder_pergunta(pergunta, [], tempo_ouvir=0.0, inicio_total=0.0)
    assert len(falado) == 1
    assert "compreendi" not in falado[0].lower()
    assert "dezesseis" in falado[0]


def test_resposta_do_agente_com_hora_nao_e_trocada_por_nao_compreendi(monkeypatch) -> None:
    falado = []
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda _frase: None)
    monkeypatch.setattr(
        escutar, "_falar_com_metricas", lambda texto, **kwargs: falado.append(texto)
    )
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda *_args: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda pergunta, historico: ("O relogio indica dezesseis horas.", "", "qwen", False),
    )

    escutar.responder_pergunta("proxima musica", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert falado == ["O relogio indica dezesseis horas."]


def test_comando_de_musica_vai_ao_agente(monkeypatch) -> None:
    visto: list[str] = []
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda *_args: None)
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *_a, **_k: None)
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda pergunta, historico: (
            visto.append(pergunta)
            or ("Avançando para a próxima música, senhor.", "", "agente", False)
        ),
    )

    escutar.processar_fala("Pr\u00f3xima m\u00fasica JARVIS", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert visto == ["Próxima música JARVIS"]


def test_relogio_de_emergencia_quando_o_modelo_cai(monkeypatch) -> None:
    falado: list[str] = []
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "legenda", lambda *_a: None)
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda texto, **_k: falado.append(texto))
    monkeypatch.setattr(
        escutar.conversa,
        "responder",
        lambda p, h: (None, "O Ollama não respondeu.", "qwen3.5:4b", False),
    )
    monkeypatch.setattr(
        escutar.respostas_rapidas, "emergencia_relogio", lambda _p: "São dez horas, senhor."
    )
    escutar.responder_pergunta("que horas são", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert falado == ["São dez horas, senhor."]
