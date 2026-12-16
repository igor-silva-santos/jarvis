"""Testes do loop de escuta (sem microfone nem modelos)."""

from pathlib import Path

import numpy as np

from voice import escutar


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

    monkeypatch.setattr(escutar, "arquivo_briefing_hoje", lambda: arquivo)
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


def test_resposta_direta_nao_avisa_ollama(monkeypatch) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda f: avisos.append(f))
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *a, **k: None)
    escutar.responder_pergunta(
        "que horas são",
        [],
        tempo_ouvir=0.5,
        inicio_total=0.0,
    )
    assert avisos == []


def test_pergunta_livre_avisa_antes_ollama(monkeypatch) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(escutar.som_pensando, "iniciar", lambda: None)
    monkeypatch.setattr(escutar.som_pensando, "parar", lambda: None)
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda f: avisos.append(f))
    monkeypatch.setattr(escutar, "_falar_com_metricas", lambda *a, **k: None)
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
    assert len(avisos) >= 1
    assert "senhor" in avisos[0].lower()


def test_gerar_briefing_registra_erro_sem_conteudo(tmp_path: Path, monkeypatch) -> None:
    log_dir = tmp_path / "logs"
    monkeypatch.setattr(escutar, "pasta_log", lambda: log_dir)
    monkeypatch.setattr(escutar, "gerar_briefing", lambda: (None, "token expirado"))
    falado: list[str] = []

    def registrar_fala(texto, **kwargs):
        falado.append(texto)

    monkeypatch.setattr(escutar.falar, "falar", registrar_fala)
    monkeypatch.setattr(escutar, "ler_briefing_cache", lambda: None)
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda _f: None)
    escutar.tratar_bom_dia()
    assert falado[-1] == "Não consegui gerar o briefing agora."
    log = (log_dir / "escutar.log").read_text(encoding="utf-8")
    assert "token expirado" in log
    assert "Briefing" not in log
