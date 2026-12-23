"""Testes da fala local, dos trechos e da recusa da nuvem."""

import sys
import types

import numpy as np
import pytest

from voice import falar


def test_fala_rapida_para_texto_curto() -> None:
    cfg = {"fala_rapida": True, "limite_fala_rapida": 400}
    assert falar._usar_voz_rapida(cfg, "Bom dia.", None) is True
    assert falar._usar_voz_rapida(cfg, "x" * 500, None) is False
    assert falar._usar_voz_rapida(cfg, "x" * 500, False) is False


def test_frase_curta_fica_em_um_trecho() -> None:
    assert falar.agrupar("Bom dia, senhor.") == ["Bom dia, senhor."]


def test_agrupa_frases_curtas_e_respeita_o_teto() -> None:
    primeira = " ".join(["um"] * 120) + "."
    segunda = " ".join(["dois"] * 120) + "."
    trechos = falar.agrupar(f"{primeira} {segunda}")
    assert len(trechos) == 2
    assert all(len(trecho.split()) <= falar.MAX_TOKENS for trecho in trechos)


def test_frase_longa_e_partida() -> None:
    trechos = falar.agrupar(" ".join(["palavra"] * 250))
    assert [len(trecho.split()) for trecho in trechos] == [150, 100]


def test_preparar_texto_tira_markdown_e_espacos() -> None:
    assert falar.preparar_texto("  **Bom**   dia,\n senhor.  ") == "Bom dia, senhor."
    assert falar.preparar_texto("**Quarta-feira**, às **15:30**.") == "Quarta-feira, às 15:30."
    assert falar.preparar_texto("   ") == ""
    assert falar.preparar_texto("À suas ordens, senhor.") == "Às suas ordens, senhor."


def test_agrupar_texto_vazio() -> None:
    assert falar.agrupar("") == []
    assert falar.agrupar("   ") == []


def test_agrupar_sem_pontuacao_fica_um_trecho() -> None:
    assert falar.agrupar("olá mundo") == ["olá mundo"]


def test_frase_longa_no_meio_fecha_o_acumulado() -> None:
    curta = "Bom dia."
    longa = " ".join(["palavra"] * 250)
    trechos = falar.agrupar(f"{curta} {longa}")
    assert [len(trecho.split()) for trecho in trechos] == [2, 150, 100]
    assert trechos[0] == curta


def test_duas_frases_no_limite_exato_ficam_juntas() -> None:
    primeira = " ".join(["um"] * 100) + "."
    segunda = " ".join(["dois"] * 100) + "."
    trechos = falar.agrupar(f"{primeira} {segunda}")
    assert len(trechos) == 1
    assert len(trechos[0].split()) == 200


def test_ordem_vozes_poe_a_principal_na_frente() -> None:
    assert falar._ordem_vozes("pm_santa") == ("pm_santa", "pm_alex", "pf_dora")
    assert falar._ordem_vozes("desconhecida") == falar.VOZES_KOKORO


def test_falar_texto_vazio_nao_faz_nada(monkeypatch) -> None:
    feitos: list[str] = []
    monkeypatch.setattr(falar, "carregar", lambda: {})
    monkeypatch.setattr(falar, "legenda", lambda origem, texto: feitos.append("legenda"))
    monkeypatch.setattr(falar, "_tocar", lambda audio, taxa=24000: feitos.append("tocar"))
    falar.falar("   ")
    assert feitos == []


def test_fala_rapida_usa_a_voz_do_windows(monkeypatch) -> None:
    usados: list[str] = []
    monkeypatch.setattr(falar, "carregar", lambda: {"fala_rapida": True, "limite_fala_rapida": 400})
    monkeypatch.setattr(falar, "legenda", lambda origem, texto: None)
    monkeypatch.setattr(falar, "_falar_windows", lambda texto, **_k: usados.append(texto))
    falar.falar("Bom dia.", rapido=True)
    assert usados == ["Bom dia."]


def test_comparar_vozes_toca_cada_voz(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(
        falar,
        "falar",
        lambda frase, voz=None, velocidade=None, motor=None: chamadas.append((frase, voz, motor)),
    )
    falar.comparar_vozes("teste")
    assert chamadas == [("teste", nome, "kokoro") for nome in falar.VOZES_KOKORO]


def test_interromper_sinaliza_e_para_o_audio(monkeypatch) -> None:
    paradas: list[str] = []
    monkeypatch.setitem(
        sys.modules, "sounddevice", types.SimpleNamespace(stop=lambda: paradas.append("sd"))
    )
    monkeypatch.setattr(falar, "_parar_windows", lambda: paradas.append("motor"))
    falar._pedido_de_parada.clear()
    falar.interromper()
    assert falar._pedido_de_parada.is_set()
    assert paradas == ["sd", "motor"]


def test_kokoro_junta_pedacos_e_falha_sem_audio(monkeypatch) -> None:
    class Item:
        def __init__(self, audio):
            self.audio = audio

    def pipeline(texto, voice, speed):
        return iter([Item(np.ones(3)), (None, None, np.full(2, 2.0))])

    monkeypatch.setattr(falar, "_pipeline_local", lambda: pipeline)
    assert falar._kokoro("oi", "pm_santa", 1.0).tolist() == [1.0, 1.0, 1.0, 2.0, 2.0]

    monkeypatch.setattr(falar, "_pipeline_local", lambda: lambda texto, voice, speed: iter([]))
    with pytest.raises(RuntimeError):
        falar._kokoro("oi", "pm_santa", 1.0)


def test_pipeline_local_carrega_uma_vez(monkeypatch) -> None:
    criados = []

    class KPipelineFalsa:
        def __init__(self, lang_code, repo_id):
            criados.append((lang_code, repo_id))

    monkeypatch.setitem(sys.modules, "kokoro", types.SimpleNamespace(KPipeline=KPipelineFalsa))
    monkeypatch.setattr(falar, "_pipeline", None)
    primeiro = falar._pipeline_local()
    segundo = falar._pipeline_local()
    assert primeiro is segundo
    assert criados == [("p", "hexgrad/Kokoro-82M")]


def test_falar_windows_usa_pyttsx3(monkeypatch) -> None:
    from voice import fala_windows

    dito = []

    class Motor:
        def setProperty(self, nome, valor):
            dito.append((nome, valor))

        def getProperty(self, nome):
            return []

        def say(self, texto):
            dito.append(texto)

        def runAndWait(self):
            dito.append("fim")

        def stop(self):
            dito.append("stop")

    monkeypatch.setitem(sys.modules, "pyttsx3", types.SimpleNamespace(init=lambda: Motor()))
    monkeypatch.setattr(fala_windows, "_motor", None)
    falar._falar_windows("oi")
    falar._falar_windows("de novo")
    assert "oi" in dito
    assert "de novo" in dito
    assert dito.count("fim") == 2


def test_tocar_reproduz_no_dispositivo(monkeypatch) -> None:
    registro = {}
    estados = [True, False]
    monkeypatch.setitem(
        sys.modules,
        "sounddevice",
        types.SimpleNamespace(
            play=lambda dados, samplerate, device: registro.update(
                dados=dados.tolist(), taxa=samplerate, aparelho=device
            ),
            wait=lambda: registro.update(esperou=True),
            stop=lambda: None,
            get_stream=lambda: types.SimpleNamespace(active=estados.pop(0) if estados else False),
        ),
    )
    monkeypatch.setattr(falar, "indice_saida", lambda: 4)
    monkeypatch.setattr("voice.interrupcao.motivo_interrupcao", lambda inicio: None)
    monkeypatch.setattr("voice.interrupcao.descartar_teclas", lambda: None)
    falar._pedido_de_parada.clear()
    falar._tocar(np.array([0.1], dtype=np.float32), 24000)
    assert registro["dados"] == pytest.approx([0.1])
    assert registro["taxa"] == 24000
    assert registro["aparelho"] == 4


def test_tocar_ignora_audio_nulo_ou_interrompido(monkeypatch) -> None:
    tocados = []
    monkeypatch.setitem(
        sys.modules,
        "sounddevice",
        types.SimpleNamespace(
            play=lambda *a, **k: tocados.append(1),
            wait=lambda: None,
            stop=lambda: None,
            get_stream=lambda: types.SimpleNamespace(active=False),
        ),
    )
    falar._pedido_de_parada.clear()
    falar._tocar(None)
    falar._pedido_de_parada.set()
    falar._tocar(np.zeros(4, dtype=np.float32))
    falar._pedido_de_parada.clear()
    assert tocados == []


def test_argumentos_le_a_linha_de_comando(monkeypatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        ["falar.py", "bom", "dia", "--voz", "pf_dora", "--velocidade", "1.1", "--windows"],
    )
    args = falar._argumentos()
    assert args.texto == ["bom", "dia"]
    assert args.voz == "pf_dora"
    assert args.velocidade == 1.1
    assert args.windows is True
    assert args.comparar is False


def test_main_comparar_falar_e_frases_de_teste(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(
        falar,
        "_argumentos",
        lambda: types.SimpleNamespace(
            comparar=True, texto=[], voz=None, velocidade=None, windows=False
        ),
    )
    monkeypatch.setattr(falar, "comparar_vozes", lambda: chamadas.append("comparar"))
    assert falar.main() == 0
    assert chamadas == ["comparar"]

    monkeypatch.setattr(
        falar,
        "_argumentos",
        lambda: types.SimpleNamespace(
            comparar=False, texto=["bom", "dia"], voz="pm_alex", velocidade=0.9, windows=True
        ),
    )
    monkeypatch.setattr(
        falar,
        "falar",
        lambda texto, voz=None, velocidade=None, motor=None: chamadas.append(
            (texto, voz, velocidade, motor)
        ),
    )
    assert falar.main() == 0
    assert chamadas[-1] == ("bom dia", "pm_alex", 0.9, "windows")

    monkeypatch.setattr(
        falar,
        "_argumentos",
        lambda: types.SimpleNamespace(
            comparar=False, texto=[], voz=None, velocidade=None, windows=False
        ),
    )
    monkeypatch.setattr(
        falar,
        "falar",
        lambda texto, voz=None, velocidade=None, motor=None: chamadas.append(texto),
    )
    falar.main()
    assert chamadas[-1] == falar.FRASES_DE_TESTE


def test_recusa_nuvem_sem_aprovacao() -> None:
    with pytest.raises(PermissionError):
        falar.falar("segredo", nuvem=True)


def test_nuvem_aprovada_continua_desligada() -> None:
    with pytest.raises(RuntimeError):
        falar.falar("segredo", nuvem=True, aprovado=True)


def test_tenta_as_vozes_seguintes(monkeypatch) -> None:
    chamadas: list[str] = []

    def falso(texto: str, voz: str, velocidade: float) -> np.ndarray:
        chamadas.append(voz)
        if voz != "pf_dora":
            raise RuntimeError("espeak")
        return np.zeros(24, dtype=np.float32)

    monkeypatch.setattr(falar, "carregar", lambda: {"fala_rapida": False, "motor": "kokoro"})
    monkeypatch.setattr(falar, "_kokoro", falso)
    monkeypatch.setattr(falar, "_tocar", lambda audio, taxa=24000: None)
    falar.falar("Bom dia, senhor.", voz="pm_alex")
    assert chamadas == ["pm_alex", "pm_santa", "pf_dora"]


def test_usa_a_voz_do_windows_se_o_kokoro_falhar(monkeypatch) -> None:
    usados: list[str] = []

    def falha(texto: str, voz: str, velocidade: float) -> np.ndarray:
        raise RuntimeError("kokoro")

    monkeypatch.setattr(falar, "carregar", lambda: {"fala_rapida": False, "motor": "kokoro"})
    monkeypatch.setattr(falar, "_kokoro", falha)
    monkeypatch.setattr(falar, "_falar_windows", lambda texto, **_k: usados.append(texto))
    falar.falar("Bom dia.")
    assert usados == ["Bom dia."]


def test_interromper_nao_segue_para_o_proximo_trecho(monkeypatch) -> None:
    toques: list[int] = []

    def tocar(audio, taxa: int = 24000) -> None:
        toques.append(1)
        falar.interromper()

    def ok(texto: str, voz: str, velocidade: float) -> np.ndarray:
        return np.zeros(8, dtype=np.float32)

    monkeypatch.setattr(falar, "carregar", lambda: {"fala_rapida": False, "motor": "kokoro"})
    monkeypatch.setattr(falar, "_kokoro", ok)
    monkeypatch.setattr(falar, "_tocar", tocar)
    primeira = " ".join(["um"] * 120) + "."
    segunda = " ".join(["dois"] * 120) + "."
    falar.falar(f"{primeira} {segunda}")
    assert toques == [1]
