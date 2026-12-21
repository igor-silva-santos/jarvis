"""Testes do loop de escuta (sem microfone nem modelos)."""

import subprocess
import sys
import types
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


def test_pasta_log_no_linux(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    assert escutar.pasta_log().parts[-4:] == (".local", "share", "jarvis-casa", "logs")


def test_ler_briefing_sem_arquivo(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(escutar, "arquivo_briefing_hoje", lambda: tmp_path / "nao-existe.txt")
    assert escutar.ler_briefing_cache() is None


def test_tratar_bom_dia_gera_e_salva(monkeypatch) -> None:
    falado: list[str] = []
    salvo: list[str] = []
    monkeypatch.setattr(escutar, "ler_briefing_cache", lambda: None)
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda frase: None)
    monkeypatch.setattr(escutar, "gerar_briefing", lambda: ("Texto novo.", None))
    monkeypatch.setattr(escutar, "salvar_briefing_cache", lambda texto: salvo.append(texto))
    monkeypatch.setattr(escutar.falar, "falar", lambda texto, **kwargs: falado.append(texto))
    escutar.tratar_bom_dia()
    assert salvo == ["Texto novo."]
    assert falado == ["Texto novo."]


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
    historico = escutar.responder_pergunta("oi", [], tempo_ouvir=0.0, inicio_total=0.0)
    assert historico == []
    assert legenda[-1] == "O Ollama não está respondendo."
    assert falado[-1] == "O Ollama não está respondendo."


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
    assert not escutar.pede_parar("para agora")


def test_pede_bom_dia_nao_dispara_em_outras_frases() -> None:
    assert not escutar.pede_bom_dia("pela manhã")


def test_pastas_por_plataforma(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    assert escutar.pasta_cache().parts[-4:] == ("AppData", "Local", "jarvis-casa", "cache")
    assert escutar.pasta_log().parts[-4:] == ("AppData", "Local", "jarvis-casa", "logs")
    monkeypatch.setattr(sys, "platform", "linux")
    assert escutar.pasta_cache().parts[-4:] == (".local", "share", "jarvis-casa", "cache")


def test_salvar_e_ler_briefing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(escutar, "pasta_cache", lambda: tmp_path)
    escutar.salvar_briefing_cache("  Briefing do dia.  ")
    assert escutar.ler_briefing_cache() == "Briefing do dia."
    escutar.arquivo_briefing_hoje().write_text("   ", encoding="utf-8")
    assert escutar.ler_briefing_cache() is None


def test_usa_respostas_rapidas_aceita_texto(monkeypatch) -> None:
    for valor, esperado in [("sim", True), ("TRUE", True), ("não", False), (False, False)]:
        monkeypatch.setattr(escutar, "carregar_cerebro", lambda v=valor: {"respostas_rapidas": v})
        assert escutar._usa_respostas_rapidas() is esperado


def test_texto_ajuda_gravacao_fixo_e_silencio(monkeypatch) -> None:
    from voice import loop_voz

    monkeypatch.setattr(
        loop_voz, "carregar_audio", lambda: {"modo_gravacao": "fixo", "segundos_gravacao": 7}
    )
    assert "7 s fixos" in escutar._texto_ajuda_gravacao()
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
    assert "até você calar" in texto
    assert "máx. 28 s" in texto


def test_gerar_briefing_sem_script(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(escutar, "SCRIPT_JARVIS", tmp_path / "nao-existe.ps1")
    assert escutar.gerar_briefing() == (None, "jarvis.ps1 não encontrado")


def test_gerar_briefing_sucesso(monkeypatch) -> None:
    monkeypatch.setattr(
        escutar.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=" Briefing pronto. ", stderr=""),
    )
    assert escutar.gerar_briefing() == ("Briefing pronto.", None)


def test_gerar_briefing_timeout(monkeypatch) -> None:
    def estoura(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="powershell", timeout=1)

    monkeypatch.setattr(escutar.subprocess, "run", estoura)
    assert escutar.gerar_briefing() == (None, "timeout ao gerar briefing")


def test_gerar_briefing_com_erro_do_comando(monkeypatch) -> None:
    monkeypatch.setattr(
        escutar.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=1, stdout="", stderr="token expirado"),
    )
    assert escutar.gerar_briefing() == (None, "token expirado")


def test_gerar_briefing_vazio(monkeypatch) -> None:
    monkeypatch.setattr(
        escutar.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="   ", stderr=""),
    )
    assert escutar.gerar_briefing() == (None, "briefing vazio")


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


def test_falar_aguarde_curto_usa_o_motor_quando_existe(monkeypatch, capsys) -> None:
    dito: list[str] = []

    class Motor:
        def setProperty(self, nome, valor) -> None:
            pass

        def say(self, frase: str) -> None:
            dito.append(frase)

        def runAndWait(self) -> None:
            pass

    modulo = types.SimpleNamespace(init=lambda: Motor())
    monkeypatch.setitem(sys.modules, "pyttsx3", modulo)
    escutar._falar_aguarde_curto("um instante")
    assert dito == ["um instante"]


def test_falar_aguarde_curto_sem_motor_imprime(monkeypatch, capsys) -> None:
    def sem_motor():
        raise RuntimeError("sem voz")

    monkeypatch.setitem(sys.modules, "pyttsx3", types.SimpleNamespace(init=sem_motor))
    escutar._falar_aguarde_curto("um instante")
    assert "um instante" in capsys.readouterr().out


def test_responder_avisa_quando_cai_no_modelo_leve(monkeypatch) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(escutar, "_falar_aguarde_curto", lambda f: avisos.append(f))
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
    assert any("modelo mais leve" in aviso for aviso in avisos)
