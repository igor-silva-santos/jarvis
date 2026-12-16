"""Escuta pelo microfone e transcreve em português, só na memória."""

from __future__ import annotations

import sys

import numpy as np

from voice.config_audio import carregar as carregar_audio
from voice.dispositivos import indice_entrada, nome_entrada

TAXA = 16000
LIMIAR_SILENCIO = 0.008
_PROMPT_PT = "Português do Brasil."


def _aparelho_whisper() -> tuple[str, str]:
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "float16"
    except Exception:
        return "cpu", "int8"
    return "cpu", "int8"


def _nome_modelo_whisper() -> str:
    cfg = carregar_audio()
    return str(cfg.get("whisper_model", "small"))


class Escuta:
    def __init__(self) -> None:
        self.modelo = _nome_modelo_whisper()
        self._whisper = None

    def transcrever(self, audio: np.ndarray, taxa: int = TAXA) -> str:
        texto = self._texto(self._carregar(), audio, taxa, vad_filter=True)
        if not texto:
            texto = self._texto(self._carregar(), audio, taxa, vad_filter=False)
        return texto

    def _carregar(self):
        if self._whisper is None:
            from faster_whisper import WhisperModel

            aparelho, precisao = _aparelho_whisper()
            self._whisper = WhisperModel(self.modelo, device=aparelho, compute_type=precisao)
            print(f"Escuta: {self.modelo} em {aparelho}.")
        return self._whisper

    @staticmethod
    def _texto(modelo, audio: np.ndarray, taxa: int, *, vad_filter: bool) -> str:
        segmentos, _info = modelo.transcribe(
            audio,
            language="pt",
            vad_filter=vad_filter,
            vad_parameters={"min_silence_duration_ms": 400, "speech_pad_ms": 280},
            beam_size=5,
            temperature=0.0,
            initial_prompt=_PROMPT_PT,
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        return " ".join(parte.text.strip() for parte in segmentos).strip()


_escuta = Escuta()


def nivel(audio: np.ndarray) -> float:
    if audio.size == 0:
        return 0.0
    return float(np.max(np.abs(audio)))


def transcrever(audio: np.ndarray, taxa: int = TAXA) -> str:
    return _escuta.transcrever(audio, taxa)


def _canais_entrada(entrada: int | None) -> int:
    import sounddevice as sd

    if entrada is None:
        return 1
    info = sd.query_devices(entrada)
    return max(1, min(int(info["max_input_channels"]), 2))


def _mono(audio: np.ndarray) -> np.ndarray:
    dados = np.asarray(audio, dtype=np.float32)
    if dados.ndim == 1:
        return dados.reshape(-1)
    return np.mean(dados, axis=1).astype(np.float32)


def deve_parar_gravacao(
    *,
    total_segundos: float,
    comecou_falar: bool,
    silencio_segundos: float,
    max_segundos: float,
    silencio_limite: float,
    minimo_antes_parar: float = 0.8,
    espera_sem_voz: float = 6.0,
) -> bool:
    if total_segundos >= max_segundos:
        return True
    if (
        comecou_falar
        and total_segundos >= minimo_antes_parar
        and silencio_segundos >= silencio_limite
    ):
        return True
    if total_segundos >= espera_sem_voz and not comecou_falar:
        return True
    return False


def _reamostrar(audio: np.ndarray, origem: int, destino: int) -> np.ndarray:
    if origem == destino or audio.size == 0:
        return audio
    destino_n = max(1, int(round(audio.size * destino / origem)))
    origem_x = np.linspace(0.0, 1.0, num=audio.size, endpoint=False)
    destino_x = np.linspace(0.0, 1.0, num=destino_n, endpoint=False)
    return np.interp(destino_x, origem_x, audio).astype(np.float32)


def _ajustar_volume(audio: np.ndarray) -> np.ndarray:
    pico = nivel(audio)
    if pico < LIMIAR_SILENCIO or pico >= 0.2:
        return audio
    ganho = min(8.0, 0.25 / pico)
    return np.clip(audio * ganho, -1.0, 1.0).astype(np.float32)


def _taxa_nativa(entrada: int | None) -> int:
    import sounddevice as sd

    if entrada is None:
        return TAXA
    info = sd.query_devices(entrada)
    return max(1, int(info.get("default_samplerate") or TAXA))


def _gravar_na_taxa(
    segundos: float,
    taxa: int,
    entrada: int | None,
    canais: int,
) -> np.ndarray:
    import sounddevice as sd

    amostras = max(1, int(segundos * taxa))
    audio = sd.rec(
        amostras,
        samplerate=taxa,
        channels=canais,
        dtype="float32",
        device=entrada,
    )
    sd.wait()
    return _mono(audio)


def _gravar_bloco(
    segundos: float,
    taxa: int,
    entrada: int | None,
    canais: int,
) -> np.ndarray:
    import sounddevice as sd

    try:
        return _gravar_na_taxa(segundos, taxa, entrada, canais)
    except sd.PortAudioError:
        nativa = _taxa_nativa(entrada)
        if nativa == taxa:
            raise
        bruto = _gravar_na_taxa(segundos, nativa, entrada, canais)
        return _reamostrar(bruto, nativa, taxa)


def gravar(segundos: float, taxa: int = TAXA) -> np.ndarray:
    entrada = indice_entrada()
    nome = nome_entrada(entrada)
    canais = _canais_entrada(entrada)
    print(f"Microfone [{entrada}] {nome}")
    print(f"Gravando {segundos:.0f} s — fale agora.")
    return _ajustar_volume(_gravar_bloco(segundos, taxa, entrada, canais))


def gravar_ate_silencio(
    *,
    max_segundos: float = 28.0,
    silencio_limite: float = 1.5,
    limiar_fala: float = 0.012,
    bloco_segundos: float = 0.12,
    taxa: int = TAXA,
) -> np.ndarray:
    entrada = indice_entrada()
    nome = nome_entrada(entrada)
    canais = _canais_entrada(entrada)
    print(f"Microfone [{entrada}] {nome}")
    print(
        f"Gravando (até {max_segundos:.0f} s). Fale com calma; "
        f"paro {silencio_limite:.1f} s depois que você calar."
    )
    partes: list[np.ndarray] = []
    total = 0.0
    silencio = 0.0
    comecou = False
    while not deve_parar_gravacao(
        total_segundos=total,
        comecou_falar=comecou,
        silencio_segundos=silencio,
        max_segundos=max_segundos,
        silencio_limite=silencio_limite,
    ):
        pedaco = _gravar_bloco(bloco_segundos, taxa, entrada, canais)
        partes.append(pedaco)
        total += bloco_segundos
        if nivel(pedaco) >= limiar_fala:
            comecou = True
            silencio = 0.0
        elif comecou:
            silencio += bloco_segundos
    if not partes:
        return np.zeros(0, dtype=np.float32)
    return _ajustar_volume(np.concatenate(partes))


def gravar_automatico() -> np.ndarray:
    cfg = carregar_audio()
    modo = str(cfg.get("modo_gravacao", "silencio")).lower()
    if modo == "fixo":
        return gravar(float(cfg.get("segundos_gravacao", 12)))
    return gravar_ate_silencio(
        max_segundos=float(cfg.get("gravacao_max_segundos", 28)),
        silencio_limite=float(cfg.get("gravacao_silencio_segundos", 1.5)),
        limiar_fala=float(cfg.get("gravacao_limiar_fala", 0.012)),
    )


def diagnosticar(audio: np.ndarray) -> None:
    volume = nivel(audio)
    print(f"Nível captado: {volume:.4f}")
    if volume < LIMIAR_SILENCIO:
        from voice.melhor_microfone import usar_melhor

        print("Não entrou som. Procurando outro microfone.")
        usar_melhor(rebusca=True)


def main() -> int:
    print("Teste de escuta — fale uma frase de dez palavras.")
    audio = gravar(8)
    diagnosticar(audio)
    texto = transcrever(audio)
    if texto:
        print(texto)
    else:
        print("(nada reconhecido)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
