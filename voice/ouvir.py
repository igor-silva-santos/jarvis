"""Escuta pelo microfone e transcreve em português, só na memória."""

from __future__ import annotations

import os
import site
import sys
from pathlib import Path

import numpy as np

from voice.config_audio import carregar as carregar_audio
from voice.debug_escuta import salvar_falha
from voice.gravacao import (
    LIMIAR_SILENCIO,
    TAXA,
    _ajustar_volume,
    _canais_entrada,
    _gravar_bloco,
    _gravar_na_taxa,
    _mono,
    _reamostrar,
    _taxa_nativa,
    aparar_silencio,
    deve_parar_gravacao,
    energia,
    gravar,
    gravar_ate_silencio,
    gravar_automatico,
    nivel,
    preparar_para_whisper,
    realcar_fala,
)

_PROMPT_PT = "O diálogo está em português do Brasil."
_DLLS_CUDA = ("cublas", "cudnn", "cuda_nvrtc")

__all__ = [
    "LIMIAR_SILENCIO",
    "TAXA",
    "_ajustar_volume",
    "_canais_entrada",
    "_gravar_bloco",
    "_gravar_na_taxa",
    "_mono",
    "_reamostrar",
    "_taxa_nativa",
    "aparar_silencio",
    "deve_parar_gravacao",
    "energia",
    "gravar",
    "gravar_ate_silencio",
    "gravar_automatico",
    "nivel",
    "preparar_para_whisper",
    "realcar_fala",
]


def _pastas_site() -> list[Path]:
    pastas = [Path(p) for p in site.getsitepackages()]
    venv = Path(sys.prefix) / "Lib" / "site-packages"
    if venv not in pastas:
        pastas.append(venv)
    return pastas


def preparar_dlls_cuda() -> list[Path]:
    """Coloca as DLLs CUDA do venv no PATH. Sem isso o Whisper vê a GPU e falha."""
    if sys.platform != "win32" or not hasattr(os, "add_dll_directory"):
        return []
    achadas: list[Path] = []
    for raiz in _pastas_site():
        for nome in _DLLS_CUDA:
            pasta = raiz / "nvidia" / nome / "bin"
            if not pasta.is_dir():
                continue
            os.add_dll_directory(str(pasta))
            os.environ["PATH"] = str(pasta) + os.pathsep + os.environ.get("PATH", "")
            achadas.append(pasta)
    return achadas


def _aparelho_whisper() -> tuple[str, str]:
    preparar_dlls_cuda()
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "int8_float16"
    except Exception:
        return "cpu", "int8"
    return "cpu", "int8"


def _nome_modelo_whisper() -> str:
    cfg = carregar_audio()
    return str(cfg.get("whisper_model", "small"))


def _escolher_aparelho() -> tuple[str, str]:
    """Na GTX 1050 de 2 GB o Whisper fica no processador para não brigar com o resto."""
    cfg = carregar_audio()
    pedido = str(cfg.get("whisper_dispositivo", "cpu")).strip().lower()
    if pedido == "cpu":
        return "cpu", "int8"
    aparelho, precisao = _aparelho_whisper()
    if pedido == "cuda":
        return aparelho, precisao
    modelo = _nome_modelo_whisper()
    if modelo in {"medium", "large", "large-v2", "large-v3"}:
        return "cpu", "int8"
    return aparelho, precisao


def _falha_cuda(erro: BaseException) -> bool:
    texto = str(erro).lower()
    return any(trecho in texto for trecho in ("cuda", "cublas", "cudnn", "nvrtc"))


class Escuta:
    def __init__(self) -> None:
        self.modelo = _nome_modelo_whisper()
        self._whisper = None
        self._forcar_cpu = False

    def transcrever(self, audio: np.ndarray, taxa: int = TAXA) -> str:
        if audio.size == 0:
            return ""
        bruto = np.asarray(audio, dtype=np.float32).reshape(-1)
        realcado = realcar_fala(bruto)
        limpo = preparar_para_whisper(aparar_silencio(realcado, taxa=taxa), taxa=taxa)
        inteiro = preparar_para_whisper(realcado, taxa=taxa)
        try:
            texto = self._resgatar(limpo, inteiro, bruto, taxa)
        except RuntimeError as erro:
            if self._forcar_cpu or not _falha_cuda(erro):
                raise
            print("CUDA da escuta falhou; tentando no processador.")
            self._whisper = None
            self._forcar_cpu = True
            texto = self._resgatar(limpo, inteiro, bruto, taxa)
        if not texto and nivel(bruto) >= 0.04:
            print(
                f"(escuta vazia com nível {nivel(bruto):.4f}, "
                f"energia {energia(bruto):.4f} e "
                f"{bruto.size / max(taxa, 1):.1f}s de áudio)"
            )
            salvo = salvar_falha(bruto, taxa)
            if salvo is not None:
                print(f"(áudio da falha em {salvo})")
        return texto

    def _resgatar(
        self,
        limpo: np.ndarray,
        inteiro: np.ndarray,
        bruto: np.ndarray,
        taxa: int,
    ) -> str:
        texto = self._transcrever_com_vad(limpo, taxa)
        if texto:
            return texto
        if nivel(bruto) < 0.03:
            return ""
        # Fala alta: tenta o áudio inteiro, sem VAD e sem descartar segmento.
        texto = self._texto(
            self._carregar(), inteiro, taxa, vad_filter=False, filtrar_silencio=False
        )
        if texto:
            return texto
        # Greedy às vezes devolve vazio em fala alta; tenta temperaturas de reserva.
        texto = self._texto(
            self._carregar(),
            inteiro,
            taxa,
            vad_filter=False,
            filtrar_silencio=False,
            temperatura=[0.0, 0.2, 0.4],
        )
        if texto:
            return texto
        if self._forcar_cpu:
            return ""
        aparelho, _precisao = _escolher_aparelho()
        if aparelho != "cuda":
            return ""
        print("CUDA não transcreveu fala alta; tentando no processador.")
        self._whisper = None
        self._forcar_cpu = True
        return self._texto(
            self._carregar(), inteiro, taxa, vad_filter=False, filtrar_silencio=False
        )

    def _transcrever_com_vad(self, audio: np.ndarray, taxa: int) -> str:
        texto = self._texto(self._carregar(), audio, taxa, vad_filter=True)
        if not texto:
            texto = self._texto(self._carregar(), audio, taxa, vad_filter=False)
        return texto

    def _carregar(self):
        if self._whisper is None:
            from faster_whisper import WhisperModel

            preparar_dlls_cuda()
            aparelho, precisao = ("cpu", "int8") if self._forcar_cpu else _escolher_aparelho()
            try:
                self._whisper = WhisperModel(self.modelo, device=aparelho, compute_type=precisao)
            except Exception:
                if aparelho == "cuda":
                    print("CUDA da escuta indisponível; usando o processador.")
                    self._forcar_cpu = True
                    aparelho, precisao = "cpu", "int8"
                    try:
                        self._whisper = WhisperModel(
                            self.modelo, device=aparelho, compute_type=precisao
                        )
                    except Exception:
                        if self.modelo == "small":
                            raise
                        print(f"Modelo {self.modelo} indisponível; usando small desta vez.")
                        self.modelo = "small"
                        self._whisper = WhisperModel(
                            "small", device=aparelho, compute_type=precisao
                        )
                elif self.modelo == "small":
                    raise
                else:
                    print(f"Modelo {self.modelo} indisponível; usando small desta vez.")
                    self.modelo = "small"
                    self._whisper = WhisperModel("small", device=aparelho, compute_type=precisao)
            print(f"Escuta: {self.modelo} em {aparelho}.")
        return self._whisper

    @staticmethod
    def _texto(
        modelo,
        audio: np.ndarray,
        taxa: int,
        *,
        vad_filter: bool,
        filtrar_silencio: bool = True,
        temperatura: float | list[float] = 0.0,
    ) -> str:
        segmentos, _info = modelo.transcribe(
            audio,
            language="pt",
            vad_filter=vad_filter,
            vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 400},
            beam_size=5,
            temperature=temperatura,
            initial_prompt=_PROMPT_PT,
            condition_on_previous_text=False,
            without_timestamps=False,
        )
        textos = []
        for parte in segmentos:
            texto = parte.text.strip()
            sem_fala = float(getattr(parte, "no_speech_prob", 0.0))
            confianca = float(getattr(parte, "avg_logprob", 0.0))
            if filtrar_silencio and sem_fala > 0.85 and confianca < -1.2:
                continue
            if texto:
                textos.append(texto)
        return " ".join(textos).strip()


_escuta = Escuta()


def aquecer() -> None:
    """Carrega o Whisper antes da primeira fala, para a transcrição não pagar a partida."""
    try:
        _escuta._carregar()
        _escuta.transcrever(np.zeros(TAXA, dtype=np.float32))
        print("Escuta pronta.")
    except Exception as erro:
        print(f"Aviso: escuta não aqueceu ({erro}).")


def transcrever(audio: np.ndarray, taxa: int = TAXA) -> str:
    return _escuta.transcrever(audio, taxa)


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
