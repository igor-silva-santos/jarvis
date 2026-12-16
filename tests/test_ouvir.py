"""Testes da troca de modelo quando a transcrição demora."""

import sys
import types

import numpy as np
import pytest

from voice import ouvir


def test_mantem_o_modelo_quando_a_frase_e_curta(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    escolhido = escuta.modelo
    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(
        escuta,
        "_texto",
        lambda modelo, audio, taxa, vad_filter=True: "bom dia",
    )

    assert escuta.transcrever(np.zeros(160, dtype=np.float32)) == "bom dia"
    assert escuta.modelo == escolhido


def test_para_apos_silencio_depois_de_falar() -> None:
    assert ouvir.deve_parar_gravacao(
        total_segundos=4.0,
        comecou_falar=True,
        silencio_segundos=1.6,
        max_segundos=28.0,
        silencio_limite=1.5,
    )


def test_nao_para_no_meio_da_frase() -> None:
    assert not ouvir.deve_parar_gravacao(
        total_segundos=3.0,
        comecou_falar=True,
        silencio_segundos=0.3,
        max_segundos=28.0,
        silencio_limite=1.5,
    )


def test_reamostrar_encolhe_quando_a_taxa_cai() -> None:
    audio = np.linspace(-1.0, 1.0, num=480, dtype=np.float32)
    saida = ouvir._reamostrar(audio, 48000, 16000)
    assert saida.dtype == np.float32
    assert saida.size == 160


def test_volume_baixo_sobe_e_silencio_fica() -> None:
    fraco = np.full(100, 0.02, dtype=np.float32)
    assert float(np.max(ouvir._ajustar_volume(fraco))) > 0.1
    mudo = np.zeros(100, dtype=np.float32)
    assert float(np.max(ouvir._ajustar_volume(mudo))) == 0.0


def test_aparelho_whisper_devolve_par() -> None:
    aparelho, precisao = ouvir._aparelho_whisper()
    assert aparelho in {"cuda", "cpu"}
    assert precisao in {"float16", "int8"}


def test_nao_piora_o_modelo_quando_demora(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    escolhido = escuta.modelo
    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(
        escuta,
        "_texto",
        lambda modelo, audio, taxa, vad_filter=True: "frase longa",
    )

    assert escuta.transcrever(np.zeros(160, dtype=np.float32)) == "frase longa"
    assert escuta.modelo == escolhido


def test_nivel_vazio_e_zero_e_pega_o_pico() -> None:
    assert ouvir.nivel(np.zeros(0, dtype=np.float32)) == 0.0
    assert ouvir.nivel(np.array([0.1, -0.3, 0.2], dtype=np.float32)) == pytest.approx(0.3)


def test_mono_media_os_canais() -> None:
    um = np.array([0.5, -0.5], dtype=np.float32)
    assert np.array_equal(ouvir._mono(um), um)
    dois = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    assert np.allclose(ouvir._mono(dois), [0.5, 0.5])


def test_para_ao_atingir_o_tempo_maximo() -> None:
    assert ouvir.deve_parar_gravacao(
        total_segundos=28.0,
        comecou_falar=False,
        silencio_segundos=0.0,
        max_segundos=28.0,
        silencio_limite=1.5,
    )


def test_para_sem_fala_depois_da_espera() -> None:
    base = dict(comecou_falar=False, silencio_segundos=0.0, max_segundos=28.0, silencio_limite=1.5)
    assert not ouvir.deve_parar_gravacao(total_segundos=5.9, **base)
    assert ouvir.deve_parar_gravacao(total_segundos=6.0, **base)


def test_nao_para_antes_do_minimo_mesmo_com_silencio() -> None:
    assert not ouvir.deve_parar_gravacao(
        total_segundos=0.5,
        comecou_falar=True,
        silencio_segundos=2.0,
        max_segundos=28.0,
        silencio_limite=1.5,
    )


def test_reamostrar_mesma_taxa_devolve_igual() -> None:
    audio = np.ones(10, dtype=np.float32)
    assert ouvir._reamostrar(audio, 16000, 16000) is audio
    assert ouvir._reamostrar(np.zeros(0, dtype=np.float32), 8000, 16000).size == 0


def test_volume_alto_fica_intacto_e_o_ganho_tem_teto() -> None:
    alto = np.full(100, 0.5, dtype=np.float32)
    assert np.array_equal(ouvir._ajustar_volume(alto), alto)
    fraco = np.full(100, 0.01, dtype=np.float32)
    assert float(np.max(ouvir._ajustar_volume(fraco))) == pytest.approx(0.08)


def test_texto_junta_segmentos_e_pede_portugues() -> None:
    registro = {}

    class Segmento:
        def __init__(self, texto: str) -> None:
            self.text = texto

    class ModeloFalso:
        def transcribe(self, audio, **opcoes):
            registro.update(opcoes)
            return iter([Segmento(" bom "), Segmento("dia ")]), None

    texto = ouvir.Escuta._texto(
        ModeloFalso(), np.zeros(8, dtype=np.float32), 16000, vad_filter=True
    )
    assert texto == "bom dia"
    assert registro["language"] == "pt"
    assert registro["vad_filter"] is True


def test_cai_para_sem_vad_quando_a_transcricao_vem_vazia(monkeypatch) -> None:
    escuta = ouvir.Escuta()
    chamadas = []

    def falso_texto(modelo, audio, taxa, *, vad_filter):
        chamadas.append(vad_filter)
        return "" if vad_filter else "ok"

    monkeypatch.setattr(escuta, "_carregar", lambda: object())
    monkeypatch.setattr(escuta, "_texto", falso_texto)
    assert escuta.transcrever(np.zeros(8, dtype=np.float32)) == "ok"
    assert chamadas == [True, False]


def test_gravar_automatico_usa_o_modo_do_config(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(
        ouvir, "carregar_audio", lambda: {"modo_gravacao": "fixo", "segundos_gravacao": 7}
    )
    monkeypatch.setattr(
        ouvir, "gravar", lambda segundos, taxa=16000: chamadas.append(("fixo", segundos))
    )
    ouvir.gravar_automatico()
    assert chamadas == [("fixo", 7.0)]

    monkeypatch.setattr(
        ouvir,
        "carregar_audio",
        lambda: {
            "modo_gravacao": "silencio",
            "gravacao_max_segundos": 10,
            "gravacao_silencio_segundos": 1.0,
            "gravacao_limiar_fala": 0.02,
        },
    )
    monkeypatch.setattr(ouvir, "gravar_ate_silencio", lambda **opcoes: chamadas.append(opcoes))
    ouvir.gravar_automatico()
    assert chamadas[-1] == {"max_segundos": 10.0, "silencio_limite": 1.0, "limiar_fala": 0.02}


def test_diagnosticar_silencio_procura_outro_microfone(monkeypatch, capsys) -> None:
    from voice import melhor_microfone

    chamadas = []
    monkeypatch.setattr(
        melhor_microfone, "usar_melhor", lambda rebusca=False: chamadas.append(rebusca)
    )
    ouvir.diagnosticar(np.zeros(100, dtype=np.float32))
    assert chamadas == [True]
    assert "Não entrou som" in capsys.readouterr().out


def test_aparelho_whisper_com_cuda(monkeypatch) -> None:
    monkeypatch.setitem(
        sys.modules, "ctranslate2", types.SimpleNamespace(get_cuda_device_count=lambda: 1)
    )
    assert ouvir._aparelho_whisper() == ("cuda", "float16")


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
    monkeypatch.setattr(ouvir, "_aparelho_whisper", lambda: ("cpu", "int8"))
    escuta = ouvir.Escuta()
    primeiro = escuta._carregar()
    segundo = escuta._carregar()
    assert primeiro is segundo
    assert criados == [(escuta.modelo, "cpu", "int8")]


def test_transcrever_usa_a_escuta_global(monkeypatch) -> None:
    chamadas = []
    falso = types.SimpleNamespace(
        transcrever=lambda audio, taxa: chamadas.append((audio.size, taxa)) or "ok"
    )
    monkeypatch.setattr(ouvir, "_escuta", falso)
    assert ouvir.transcrever(np.zeros(8, dtype=np.float32)) == "ok"
    assert chamadas == [(8, ouvir.TAXA)]


def test_main_mostra_texto_ou_aviso(monkeypatch, capsys) -> None:
    monkeypatch.setattr(ouvir, "gravar", lambda segundos: np.zeros(8, dtype=np.float32))
    monkeypatch.setattr(ouvir, "diagnosticar", lambda audio: None)
    monkeypatch.setattr(ouvir, "transcrever", lambda audio: "")
    assert ouvir.main() == 0
    assert "(nada reconhecido)" in capsys.readouterr().out
    monkeypatch.setattr(ouvir, "transcrever", lambda audio: "bom dia")
    assert ouvir.main() == 0
    assert "bom dia" in capsys.readouterr().out


def test_diagnosticar_com_som_nao_troca(monkeypatch) -> None:
    from voice import melhor_microfone

    chamadas = []
    monkeypatch.setattr(
        melhor_microfone, "usar_melhor", lambda rebusca=False: chamadas.append(rebusca)
    )
    ouvir.diagnosticar(np.full(100, 0.5, dtype=np.float32))
    assert chamadas == []
