"""Fala em português no alto-falante. O texto não sai do computador."""

from __future__ import annotations

import argparse
import re
import sys
import threading
import time

import numpy as np

from voice.config_audio import VOZES_KOKORO, carregar
from voice.dispositivos import indice_saida
from voice.fala_windows import falar as _falar_windows_motor
from voice.fala_windows import parar as _parar_windows
from voice.legenda import mostrar as legenda
from voice.voz_clonada import MOTORES as MOTORES_CLONE

TAXA = 24000
MAX_TOKENS = 200
FRASE_COMPARACAO = "Bom dia, senhor. São vinte e dois de outubro. A conta de luz vence amanhã."
FRASES_DE_TESTE = (
    "Vinte e dois de outubro de dois mil e vinte e seis. "
    "Mil duzentos e cinquenta reais. "
    "Igor. "
    "A sigla é inteligência artificial."
)

_pedido_de_parada = threading.Event()
_ouvir_de_novo = threading.Event()
_pipeline = None


def preparar_texto(texto: str) -> str:
    limpo = re.sub(r"[*_`#]+", "", texto)
    limpo = re.sub(r"\s+", " ", limpo).strip()
    limpo = re.sub(r"\bÀ suas\b", "Às suas", limpo)
    limpo = re.sub(r"\bà suas\b", "às suas", limpo)
    return limpo


def agrupar(texto: str) -> list[str]:
    blocos: list[str] = []
    atual: list[str] = []
    contagem = 0
    for frase in _frases(texto):
        palavras = frase.split()
        if len(palavras) > MAX_TOKENS:
            bloco_atual, contagem = _fechar(blocos, atual, contagem)
            atual = bloco_atual
            for inicio in range(0, len(palavras), 150):
                blocos.append(" ".join(palavras[inicio : inicio + 150]))
            continue
        if atual and contagem + len(palavras) > MAX_TOKENS:
            bloco_atual, contagem = _fechar(blocos, atual, contagem)
            atual = bloco_atual
        atual.append(frase)
        contagem += len(palavras)
    if atual:
        blocos.append(" ".join(atual))
    return blocos


def aquecer_voz() -> None:
    """Carrega o motor de fala para o briefing não travar depois."""
    cfg = carregar()
    motor = str(cfg.get("motor", "kokoro"))
    if motor == "windows" or bool(cfg.get("fala_rapida", False)):
        try:
            from voice.fala_windows import aquecer as aquecer_windows

            aquecer_windows()
        except Exception as erro:
            print(f"Aviso: voz do Windows não aqueceu ({erro}).")
        if bool(cfg.get("fala_rapida", False)):
            print("Fala rápida ligada: respostas curtas usam a voz do Windows.")
        return
    if motor in MOTORES_CLONE:
        try:
            from voice.voz_clonada import aquecer as aquecer_clone

            aquecer_clone()
            print("Voz clonada pronta para textos longos.")
        except Exception as erro:
            print(f"Aviso: voz clonada não aqueceu ({erro}).")
        return
    voz = str(cfg.get("voz", "pm_alex"))
    ritmo = float(cfg.get("velocidade", 0.92))
    try:
        _kokoro("Pronto.", voz, ritmo)
        print("Voz Kokoro pronta para textos longos.")
    except Exception as erro:
        print(f"Aviso: Kokoro não aqueceu ({erro}).")


def falar(
    texto: str,
    *,
    nuvem: bool = False,
    aprovado: bool = False,
    voz: str | None = None,
    velocidade: float | None = None,
    motor: str | None = None,
    rapido: bool | None = None,
    mostrar_legenda: bool = True,
    quem: str = "jarvis",
) -> None:
    if nuvem:
        _recusar_nuvem(aprovado)
    cfg = carregar()
    limpo = preparar_texto(texto)
    if not limpo:
        return
    escolhida = voz or str(cfg.get("voz", "pm_alex"))
    ritmo = velocidade if velocidade is not None else float(cfg.get("velocidade", 0.92))
    modo = motor or str(cfg.get("motor", "kokoro"))
    if motor is None and _usar_voz_rapida(cfg, limpo, rapido):
        modo = "windows"
    _pedido_de_parada.clear()
    legenda_mostrada = False
    for trecho in agrupar(limpo):
        if _pedido_de_parada.is_set():
            return
        if modo == "windows":
            if mostrar_legenda and not legenda_mostrada:
                legenda("JARVIS", limpo)
                legenda_mostrada = True
            _falar_windows(trecho, quem=quem)
        else:
            if modo in MOTORES_CLONE:
                ritmo_clone = (
                    velocidade
                    if velocidade is not None
                    else float(cfg.get("clone_velocidade", 1.0))
                )
                audio = _sintetizar_clone(trecho, escolhida, ritmo_clone)
            else:
                audio = _sintetizar(trecho, escolhida, ritmo)
            if mostrar_legenda and not legenda_mostrada:
                legenda("JARVIS", limpo)
                legenda_mostrada = True
            _tocar(audio)
        if _pedido_de_parada.is_set():
            return


def comparar_vozes(frase: str = FRASE_COMPARACAO) -> None:
    for nome in VOZES_KOKORO:
        print(f"--- Voz {nome} ---")
        falar(frase, voz=nome, velocidade=0.92, motor="kokoro")


def interromper(*, ouvir_depois: bool = False) -> None:
    _pedido_de_parada.set()
    if ouvir_depois:
        _ouvir_de_novo.set()
    try:
        import sounddevice as sd

        sd.stop()
    except Exception:
        pass
    _parar_windows()


def consumir_ouvir_de_novo() -> bool:
    if not _ouvir_de_novo.is_set():
        return False
    _ouvir_de_novo.clear()
    return True


def _usar_voz_rapida(cfg: dict, texto: str, rapido: bool | None) -> bool:
    if rapido is True:
        return True
    if rapido is False:
        return False
    if not bool(cfg.get("fala_rapida", True)):
        return False
    limite = int(cfg.get("limite_fala_rapida", 280))
    return len(texto) <= limite


def _recusar_nuvem(aprovado: bool) -> None:
    if not aprovado:
        raise PermissionError("A voz em nuvem exige a sua aprovação.")
    raise RuntimeError("A voz em nuvem está desligada. O texto fica no computador.")


def _frases(texto: str) -> list[str]:
    partes = re.split(r"(?<=[.!?])\s+", texto.strip())
    return [parte for parte in partes if parte.strip()]


def _fechar(blocos: list[str], atual: list[str], contagem: int) -> tuple[list[str], int]:
    if atual:
        blocos.append(" ".join(atual))
    return [], 0


def _ordem_vozes(principal: str) -> tuple[str, ...]:
    restantes = [item for item in VOZES_KOKORO if item != principal]
    if principal in VOZES_KOKORO:
        return (principal, *restantes)
    return VOZES_KOKORO


def _sintetizar_clone(texto: str, principal: str, velocidade: float) -> np.ndarray | None:
    try:
        from voice.voz_clonada import sintetizar

        return sintetizar(texto, velocidade=velocidade)
    except Exception as erro:
        print(f"Voz clonada indisponível ({erro}). Usando o Kokoro.")
        return _sintetizar(texto, principal, velocidade)


def _sintetizar(texto: str, principal: str, velocidade: float) -> np.ndarray | None:
    ultimo: Exception | None = None
    for voz in _ordem_vozes(principal):
        try:
            return _kokoro(texto, voz, velocidade)
        except Exception as erro:
            ultimo = erro
            print(f"Voz {voz} indisponível. Tentando a próxima.")
    print(f"Kokoro indisponível ({ultimo}). Usando a voz do Windows.")
    _falar_windows(texto)
    return None


def _kokoro(texto: str, voz: str, velocidade: float) -> np.ndarray:
    pedacos = []
    for item in _pipeline_local()(texto, voice=voz, speed=velocidade):
        audio = item.audio if hasattr(item, "audio") else item[-1]
        pedacos.append(np.asarray(audio, dtype=np.float32).reshape(-1))
    if not pedacos:
        raise RuntimeError("O Kokoro não devolveu áudio.")
    return np.concatenate(pedacos)


def _pipeline_local():
    global _pipeline
    if _pipeline is None:
        from kokoro import KPipeline

        _pipeline = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
    return _pipeline


def _falar_windows(texto: str, *, quem: str = "jarvis") -> None:
    _falar_windows_motor(texto, quem=quem)


def _tocar(audio: np.ndarray | None, taxa: int = TAXA) -> None:
    if audio is None or _pedido_de_parada.is_set():
        return
    import sounddevice as sd

    from voice.interrupcao import descartar_teclas, motivo_interrupcao

    descartar_teclas()
    sd.play(np.asarray(audio, dtype=np.float32), samplerate=taxa, device=indice_saida())
    inicio = time.perf_counter()
    viu_ativo = False
    while True:
        if _pedido_de_parada.is_set():
            sd.stop()
            return
        motivo = motivo_interrupcao(inicio=inicio)
        if motivo:
            interromper(ouvir_depois=(motivo == "ouvir"))
            return
        fluxo = sd.get_stream()
        ativo = fluxo is not None and bool(getattr(fluxo, "active", False))
        if ativo:
            viu_ativo = True
        elif viu_ativo or (time.perf_counter() - inicio) > 1.5:
            return
        time.sleep(0.04)


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Testa a voz local do JARVIS.")
    parser.add_argument("texto", nargs="*", help="Texto para falar.")
    parser.add_argument("--comparar", action="store_true", help="Toca as três vozes Kokoro.")
    parser.add_argument("--voz", choices=VOZES_KOKORO)
    parser.add_argument("--velocidade", type=float)
    parser.add_argument(
        "--windows",
        action="store_true",
        help="Usa a voz do Windows (só para comparar; costuma ser pior em português).",
    )
    parser.add_argument(
        "--clone",
        action="store_true",
        help="Usa a voz clonada (XTTS). Precisa da amostra WAV e do pacote coqui-tts.",
    )
    return parser.parse_args()


def main() -> int:
    args = _argumentos()
    if args.comparar:
        comparar_vozes()
        return 0
    texto = " ".join(args.texto) if args.texto else FRASES_DE_TESTE
    if args.windows:
        motor = "windows"
    elif getattr(args, "clone", False):
        motor = "clone"
    else:
        motor = None
    falar(texto, voz=args.voz, velocidade=args.velocidade, motor=motor)
    return 0


if __name__ == "__main__":
    sys.exit(main())
