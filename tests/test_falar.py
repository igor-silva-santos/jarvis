"""Testes da fala local, dos trechos e da recusa da nuvem."""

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
    assert falar.preparar_texto("   ") == ""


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

    monkeypatch.setattr(falar, "_kokoro", falso)
    monkeypatch.setattr(falar, "_tocar", lambda audio, taxa=24000: None)
    falar.falar("Bom dia, senhor.", voz="pm_alex")
    assert chamadas == ["pm_alex", "pm_santa", "pf_dora"]


def test_usa_a_voz_do_windows_se_o_kokoro_falhar(monkeypatch) -> None:
    usados: list[str] = []

    def falha(texto: str, voz: str, velocidade: float) -> np.ndarray:
        raise RuntimeError("kokoro")

    monkeypatch.setattr(falar, "_kokoro", falha)
    monkeypatch.setattr(falar, "_falar_windows", lambda texto: usados.append(texto))
    falar.falar("Bom dia.")
    assert usados == ["Bom dia."]


def test_aquecer_voz_nao_faz_nada_no_motor_windows(monkeypatch) -> None:
    chamadas: list[str] = []
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "windows"})
    monkeypatch.setattr(falar, "_kokoro", lambda *a: chamadas.append("kokoro"))
    falar.aquecer_voz()
    assert chamadas == []


def test_aquecer_voz_carrega_o_kokoro(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        falar, "carregar", lambda: {"motor": "kokoro", "voz": "pm_santa", "velocidade": 0.9}
    )
    monkeypatch.setattr(
        falar, "_kokoro", lambda texto, voz, velocidade: np.zeros(4, dtype=np.float32)
    )
    falar.aquecer_voz()
    assert "Kokoro pronta" in capsys.readouterr().out


def test_aquecer_voz_avisa_quando_falha(monkeypatch, capsys) -> None:
    monkeypatch.setattr(falar, "carregar", lambda: {"motor": "kokoro"})

    def falha(*args):
        raise RuntimeError("sem modelo")

    monkeypatch.setattr(falar, "_kokoro", falha)
    falar.aquecer_voz()
    assert "não aqueceu" in capsys.readouterr().out


def test_interromper_nao_segue_para_o_proximo_trecho(monkeypatch) -> None:
    toques: list[int] = []

    def tocar(audio, taxa: int = 24000) -> None:
        toques.append(1)
        falar.interromper()

    def ok(texto: str, voz: str, velocidade: float) -> np.ndarray:
        return np.zeros(8, dtype=np.float32)

    monkeypatch.setattr(falar, "_kokoro", ok)
    monkeypatch.setattr(falar, "_tocar", tocar)
    primeira = " ".join(["um"] * 120) + "."
    segunda = " ".join(["dois"] * 120) + "."
    falar.falar(f"{primeira} {segunda}")
    assert toques == [1]
