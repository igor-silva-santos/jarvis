"""Síntese local com a voz clonada (XTTS-v2). O texto e o áudio ficam no PC."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from voice.config_audio import carregar

MODELO = "tts_models/multilingual/multi-dataset/xtts_v2"
TAXA = 24000
MOTORES = frozenset({"clone", "xtts", "xtts_v2"})
NOME_ARQUIVO = "amostra.wav"

_modelo = None
_leitura_wav_pronta = False


def pasta_padrao() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "jarvis-casa" / "voz"


def caminho_amostra(cfg: dict | None = None) -> Path:
    dados = cfg if cfg is not None else carregar()
    bruto = str(dados.get("amostra_voz", "")).strip()
    if bruto:
        return Path(bruto).expanduser()
    env = os.environ.get("JARVIS_VOZ_AMOSTRA", "").strip()
    if env:
        return Path(env).expanduser()
    return pasta_padrao() / NOME_ARQUIVO


def amostra_pronta(caminho: Path | None = None) -> Path:
    alvo = caminho if caminho is not None else caminho_amostra()
    if alvo.suffix.lower() != ".wav":
        raise ValueError("A amostra da voz clonada precisa ser um arquivo .wav.")
    if not alvo.is_file():
        raise FileNotFoundError(
            f"Amostra de voz não encontrada em {alvo}. Grave com: python -m voice.gravar_amostra"
        )
    return alvo


def aquecer() -> None:
    amostra_pronta()
    _carregar()


def sintetizar(texto: str, velocidade: float = 1.0) -> np.ndarray:
    modelo = _carregar()
    wav = _amostra_limpa()
    idioma = str(carregar().get("clone_idioma", "pt")).strip() or "pt"
    argumentos = {
        "text": texto,
        "speaker_wav": str(wav),
        "language": idioma,
        "sound_norm_refs": True,
        "gpt_cond_len": 30,
        "gpt_cond_chunk_len": 6,
        "max_ref_len": 30,
        "temperature": 0.75,
        "split_sentences": False,
    }
    try:
        saida = modelo.tts(**argumentos, speed=float(velocidade))
    except TypeError:
        saida = modelo.tts(text=texto, speaker_wav=str(wav), language=idioma)
    audio = np.asarray(saida, dtype=np.float32).reshape(-1)
    if audio.size == 0:
        raise RuntimeError("O XTTS não devolveu áudio.")
    audio = _normalizar_saida(audio)
    _salvar_ultimo(audio)
    return audio


def _amostra_limpa() -> Path:
    return amostra_pronta()


def _salvar_ultimo(audio: np.ndarray) -> None:
    import wave

    destino = pasta_padrao() / "ultimo_clone.wav"
    destino.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(np.asarray(audio, dtype=np.float32).reshape(-1), -1.0, 1.0)
    ints = (pcm * 32767.0).astype(np.int16)
    with wave.open(str(destino), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(TAXA)
        arquivo.writeframes(ints.tobytes())


def _normalizar_saida(audio: np.ndarray) -> np.ndarray:
    pico = float(np.max(np.abs(audio))) if audio.size else 0.0
    if pico <= 0:
        return audio
    return np.clip(audio * (0.89 / pico), -1.0, 1.0).astype(np.float32)


def _dispositivo() -> str:
    pedido = str(carregar().get("clone_dispositivo", "cpu")).strip().lower()
    if pedido == "cuda":
        return "cuda"
    return "cpu"


def _garantir_leitura_wav() -> None:
    """Lê WAV pelo soundfile. O torchaudio 2.9+ exige TorchCodec e FFmpeg shared."""
    global _leitura_wav_pronta
    if _leitura_wav_pronta:
        return
    import torch
    import torchaudio

    original = torchaudio.load

    def load(uri, *args, **kwargs):
        caminho = str(uri)
        if caminho.lower().endswith(".wav"):
            import soundfile as sf

            dados, taxa = sf.read(caminho, dtype="float32", always_2d=True)
            tensor = torch.from_numpy(np.ascontiguousarray(dados.T))
            return tensor, int(taxa)
        return original(uri, *args, **kwargs)

    torchaudio.load = load
    _leitura_wav_pronta = True


def _carregar():
    global _modelo
    if _modelo is None:
        os.environ.setdefault("COQUI_TOS_AGREED", "1")
        _garantir_leitura_wav()
        from TTS.api import TTS

        _modelo = TTS(MODELO).to(_dispositivo())
    return _modelo
