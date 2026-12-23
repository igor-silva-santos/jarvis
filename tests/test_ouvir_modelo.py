"""Carga do Whisper, CUDA e aquecimento da escuta."""

import sys
import types

import numpy as np

from voice import ouvir


def test_preparar_dlls_cuda_no_windows(monkeypatch, tmp_path) -> None:
    pasta = tmp_path / "nvidia" / "cublas" / "bin"
    pasta.mkdir(parents=True)
    monkeypatch.setattr(ouvir.sys, "platform", "win32")
    monkeypatch.setattr(ouvir.os, "add_dll_directory", lambda caminho: None, raising=False)
    monkeypatch.setattr(ouvir, "_pastas_site", lambda: [tmp_path])
    monkeypatch.setenv("PATH", "C:\\Windows")
    achadas = ouvir.preparar_dlls_cuda()
    assert achadas == [pasta]
    assert str(pasta) in ouvir.os.environ["PATH"]


def test_transcrever_cai_para_cpu_quando_cuda_falha(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    chamadas = {"n": 0}

    def falso_vad(audio, taxa):
        chamadas["n"] += 1
        if chamadas["n"] == 1:
            raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
        return "que horas sao"

    monkeypatch.setattr(escuta, "_transcrever_com_vad", falso_vad)
    assert escuta.transcrever(np.zeros(160, dtype=np.float32)) == "que horas sao"
    assert escuta._forcar_cpu is True
    assert chamadas["n"] == 2


def test_aparelho_whisper_com_cuda(monkeypatch) -> None:
    monkeypatch.setitem(
        sys.modules, "ctranslate2", types.SimpleNamespace(get_cuda_device_count=lambda: 1)
    )
    assert ouvir._aparelho_whisper() == ("cuda", "int8_float16")


def test_aparelho_whisper_sem_cuda(monkeypatch) -> None:
    monkeypatch.setitem(
        sys.modules, "ctranslate2", types.SimpleNamespace(get_cuda_device_count=lambda: 0)
    )
    assert ouvir._aparelho_whisper() == ("cpu", "int8")


def test_aparelho_whisper_quando_a_importacao_falha(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "ctranslate2", None)
    assert ouvir._aparelho_whisper() == ("cpu", "int8")


def test_carregar_cria_o_modelo_uma_vez(monkeypatch) -> None:
    criados = []

    class WhisperModelFalso:
        def __init__(self, modelo, device, compute_type):
            criados.append((modelo, device, compute_type))

    monkeypatch.setitem(
        sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=WhisperModelFalso)
    )
    monkeypatch.setattr(ouvir, "_escolher_aparelho", lambda: ("cpu", "int8"))
    escuta = ouvir.Escuta()
    primeiro = escuta._carregar()
    segundo = escuta._carregar()
    assert primeiro is segundo
    assert criados == [(escuta.modelo, "cpu", "int8")]


def test_modelo_maior_cai_para_small_se_nao_carregar(monkeypatch) -> None:
    criados = []

    class WhisperModelFalso:
        def __init__(self, modelo, device, compute_type):
            criados.append(modelo)
            if modelo == "medium":
                raise RuntimeError("modelo indisponivel")

    monkeypatch.setitem(
        sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=WhisperModelFalso)
    )
    monkeypatch.setattr(ouvir, "_escolher_aparelho", lambda: ("cpu", "int8"))
    escuta = ouvir.Escuta()
    escuta.modelo = "medium"

    assert escuta._carregar() is not None
    assert criados == ["medium", "small"]
    assert escuta.modelo == "small"


def test_aquecer_carrega_e_transcreve_silencio(monkeypatch, capsys) -> None:
    chamadas = []
    monkeypatch.setattr(ouvir._escuta, "_carregar", lambda: chamadas.append("carregar"))
    monkeypatch.setattr(
        ouvir._escuta,
        "transcrever",
        lambda audio, taxa=ouvir.TAXA: chamadas.append(audio.size) or "",
    )
    ouvir.aquecer()
    assert chamadas == ["carregar", ouvir.TAXA]
    assert "Escuta pronta." in capsys.readouterr().out


def test_aquecer_avisa_quando_falha(monkeypatch, capsys) -> None:
    def falha():
        raise RuntimeError("sem modelo")

    monkeypatch.setattr(ouvir._escuta, "_carregar", falha)
    ouvir.aquecer()
    assert "aqueceu" in capsys.readouterr().out


def test_aparelho_whisper_devolve_par() -> None:
    aparelho, precisao = ouvir._aparelho_whisper()
    assert aparelho in {"cuda", "cpu"}
    assert precisao in {"float16", "int8_float16", "int8"}


def test_escolhe_cpu_quando_o_yaml_pede(monkeypatch) -> None:
    monkeypatch.setattr(
        ouvir, "carregar_audio", lambda: {"whisper_dispositivo": "cpu", "whisper_model": "small"}
    )
    assert ouvir._escolher_aparelho() == ("cpu", "int8")


def test_medium_em_auto_fica_no_processador(monkeypatch) -> None:
    monkeypatch.setattr(
        ouvir,
        "carregar_audio",
        lambda: {"whisper_dispositivo": "auto", "whisper_model": "medium"},
    )
    monkeypatch.setattr(ouvir, "_aparelho_whisper", lambda: ("cuda", "int8_float16"))
    assert ouvir._escolher_aparelho() == ("cpu", "int8")
