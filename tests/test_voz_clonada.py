"""Testes da voz clonada, sem baixar o XTTS."""

import sys
import types
from pathlib import Path

import numpy as np
import pytest

from voice import voz_clonada


def test_caminho_amostra_usa_o_yaml(tmp_path: Path) -> None:
    alvo = tmp_path / "minha.wav"
    assert voz_clonada.caminho_amostra({"amostra_voz": str(alvo)}) == alvo


def test_caminho_amostra_usa_a_variavel_de_ambiente(monkeypatch, tmp_path: Path) -> None:
    alvo = tmp_path / "env.wav"
    monkeypatch.setenv("JARVIS_VOZ_AMOSTRA", str(alvo))
    assert voz_clonada.caminho_amostra({"amostra_voz": ""}) == alvo


def test_caminho_amostra_cai_na_pasta_local(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("JARVIS_VOZ_AMOSTRA", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    esperado = tmp_path / "jarvis-casa" / "voz" / "amostra.wav"
    assert voz_clonada.caminho_amostra({"amostra_voz": ""}) == esperado


def test_amostra_pronta_exige_wav_existente(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        voz_clonada.amostra_pronta(tmp_path / "voz.mp3")
    with pytest.raises(FileNotFoundError):
        voz_clonada.amostra_pronta(tmp_path / "falta.wav")
    wav = tmp_path / "ok.wav"
    wav.write_bytes(b"RIFF")
    assert voz_clonada.amostra_pronta(wav) == wav


def test_sintetizar_chama_o_xtts_com_a_amostra(monkeypatch, tmp_path: Path) -> None:
    wav = tmp_path / "amostra.wav"
    wav.write_bytes(b"RIFF")
    visto: dict = {}

    class Modelo:
        def tts(self, **kwargs):
            visto.update(kwargs)
            return [0.1, -0.2, 0.3]

    monkeypatch.setattr(voz_clonada, "_carregar", lambda: Modelo())
    monkeypatch.setattr(voz_clonada, "_amostra_limpa", lambda: wav)
    monkeypatch.setattr(voz_clonada, "carregar", lambda: {"clone_idioma": "pt"})
    monkeypatch.setattr(voz_clonada, "_salvar_ultimo", lambda audio: None)
    audio = voz_clonada.sintetizar("Bom dia.", velocidade=1.0)
    escala = 0.89 / 0.3
    assert audio.tolist() == pytest.approx([0.1 * escala, -0.2 * escala, 0.3 * escala])
    assert visto["text"] == "Bom dia."
    assert visto["speaker_wav"] == str(wav)
    assert visto["language"] == "pt"
    assert visto["speed"] == 1.0
    assert visto["sound_norm_refs"] is True
    assert visto["gpt_cond_len"] == 30
    assert visto["max_ref_len"] == 30
    assert visto["temperature"] == 0.75
    assert visto["split_sentences"] is False


def test_sintetizar_repete_sem_speed_se_a_api_nao_aceitar(monkeypatch, tmp_path: Path) -> None:
    wav = tmp_path / "amostra.wav"
    wav.write_bytes(b"RIFF")
    chamadas: list[dict] = []

    class Modelo:
        def tts(self, **kwargs):
            chamadas.append(kwargs)
            if "speed" in kwargs:
                raise TypeError("speed")
            return np.zeros(4, dtype=np.float32)

    monkeypatch.setattr(voz_clonada, "_carregar", lambda: Modelo())
    monkeypatch.setattr(voz_clonada, "_amostra_limpa", lambda: wav)
    monkeypatch.setattr(voz_clonada, "carregar", lambda: {"clone_idioma": "pt"})
    monkeypatch.setattr(voz_clonada, "_salvar_ultimo", lambda audio: None)
    audio = voz_clonada.sintetizar("Oi.", velocidade=1.0)
    assert audio.size == 4
    assert "speed" in chamadas[0]
    assert "speed" not in chamadas[1]


def test_sintetizar_falha_sem_audio(monkeypatch, tmp_path: Path) -> None:
    wav = tmp_path / "amostra.wav"
    wav.write_bytes(b"RIFF")

    class Modelo:
        def tts(self, **kwargs):
            return []

    monkeypatch.setattr(voz_clonada, "_carregar", lambda: Modelo())
    monkeypatch.setattr(voz_clonada, "_amostra_limpa", lambda: wav)
    monkeypatch.setattr(voz_clonada, "carregar", lambda: {"clone_idioma": "pt"})
    monkeypatch.setattr(voz_clonada, "_salvar_ultimo", lambda audio: None)
    with pytest.raises(RuntimeError):
        voz_clonada.sintetizar("Oi.")


def test_carregar_forca_cpu_e_guarda_o_modelo(monkeypatch) -> None:
    criados: list[str] = []

    class TTSFalsa:
        def __init__(self, nome):
            criados.append(nome)

        def to(self, dispositivo):
            criados.append(dispositivo)
            return self

    monkeypatch.setitem(sys.modules, "TTS", types.SimpleNamespace())
    monkeypatch.setitem(sys.modules, "TTS.api", types.SimpleNamespace(TTS=TTSFalsa))
    monkeypatch.setattr(voz_clonada, "carregar", lambda: {"clone_dispositivo": "cpu"})
    monkeypatch.setattr(voz_clonada, "_modelo", None)
    primeiro = voz_clonada._carregar()
    segundo = voz_clonada._carregar()
    assert primeiro is segundo
    assert criados == [voz_clonada.MODELO, "cpu"]


def test_dispositivo_desconhecido_vira_cpu(monkeypatch) -> None:
    monkeypatch.setattr(voz_clonada, "carregar", lambda: {"clone_dispositivo": "gpu"})
    assert voz_clonada._dispositivo() == "cpu"
    monkeypatch.setattr(voz_clonada, "carregar", lambda: {"clone_dispositivo": "cuda"})
    assert voz_clonada._dispositivo() == "cuda"


def test_aquecer_confere_amostra_e_carrega(monkeypatch) -> None:
    passos: list[str] = []
    monkeypatch.setattr(voz_clonada, "amostra_pronta", lambda caminho=None: passos.append("wav"))
    monkeypatch.setattr(voz_clonada, "_carregar", lambda: passos.append("modelo"))
    voz_clonada.aquecer()
    assert passos == ["wav", "modelo"]


def test_leitura_wav_usa_soundfile_sem_torchcodec(monkeypatch, tmp_path: Path) -> None:
    import wave

    import torchaudio

    wav = tmp_path / "tom.wav"
    with wave.open(str(wav), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(22050)
        arquivo.writeframes(b"\x00\x10" * 2205)

    monkeypatch.setattr(voz_clonada, "_leitura_wav_pronta", False)
    voz_clonada._garantir_leitura_wav()
    audio, taxa = torchaudio.load(str(wav))
    assert taxa == 22050
    assert tuple(audio.shape) == (1, 2205)
    assert float(audio.abs().max()) > 0


def test_amostra_limpa_usa_o_wav_original(monkeypatch, tmp_path: Path) -> None:
    wav = tmp_path / "amostra.wav"
    wav.write_bytes(b"RIFF")
    monkeypatch.setattr(voz_clonada, "amostra_pronta", lambda caminho=None: wav)
    assert voz_clonada._amostra_limpa() == wav


def test_salvar_ultimo_grava_wav_mono(monkeypatch, tmp_path: Path) -> None:
    import wave

    monkeypatch.setattr(voz_clonada, "pasta_padrao", lambda: tmp_path)
    voz_clonada._salvar_ultimo(np.array([0.0, 0.5, -0.5], dtype=np.float32))
    destino = tmp_path / "ultimo_clone.wav"
    with wave.open(str(destino), "rb") as arquivo:
        assert arquivo.getnchannels() == 1
        assert arquivo.getframerate() == voz_clonada.TAXA
        assert arquivo.getnframes() == 3
