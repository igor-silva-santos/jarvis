"""Fala em português no alto-falante. O texto não sai do computador."""

from __future__ import annotations

import argparse
import re
import sys
import threading

import numpy as np

from voice.config_audio import VOZES_KOKORO, carregar
from voice.dispositivos import indice_saida
from voice.legenda import mostrar as legenda

TAXA = 24000
MAX_TOKENS = 200
FRASE_COMPARACAO = (
    "Bom dia, senhor. São vinte e dois de outubro. "
    "A conta de luz vence amanhã."
)
FRASES_DE_TESTE = (
    "Vinte e dois de outubro de dois mil e vinte e seis. "
    "Mil duzentos e cinquenta reais. "
    "Igor. "
    "A sigla é inteligência artificial."
)

_pedido_de_parada = threading.Event()
_pipeline = None
_motor_windows = None


def preparar_texto(texto: str) -> str:
    limpo = re.sub(r"\*\*", "", texto)
    limpo = re.sub(r"\s+", " ", limpo).strip()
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
    """Carrega o Kokoro em segundo plano para o briefing não travar depois."""
    cfg = carregar()
    if str(cfg.get("motor", "kokoro")) == "windows":
        return
    voz = str(cfg.get("voz", "pm_santa"))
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
) -> None:
    if nuvem:
        _recusar_nuvem(aprovado)
    cfg = carregar()
    limpo = preparar_texto(texto)
    if not limpo:
        return
    if mostrar_legenda:
        legenda("JARVIS", limpo)
    escolhida = voz or str(cfg.get("voz", "pm_santa"))
    ritmo = velocidade if velocidade is not None else float(cfg.get("velocidade", 0.92))
    modo = motor or str(cfg.get("motor", "kokoro"))
    if _usar_voz_rapida(cfg, limpo, rapido):
        modo = "windows"
    _pedido_de_parada.clear()
    for trecho in agrupar(limpo):
        if _pedido_de_parada.is_set():
            return
        if modo == "windows":
            _falar_windows(trecho)
        else:
            _tocar(_sintetizar(trecho, escolhida, ritmo))
        if _pedido_de_parada.is_set():
            return


def comparar_vozes(frase: str = FRASE_COMPARACAO) -> None:
    for nome in VOZES_KOKORO:
        print(f"--- Voz {nome} ---")
        falar(frase, voz=nome, velocidade=0.92, motor="kokoro")


def interromper() -> None:
    _pedido_de_parada.set()
    try:
        import sounddevice as sd

        sd.stop()
    except Exception:
        pass
    if _motor_windows is not None:
        _motor_windows.stop()


def _usar_voz_rapida(cfg: dict, texto: str, rapido: bool | None) -> bool:
    if rapido is True:
        return True
    if rapido is False:
        return False
    if not bool(cfg.get("fala_rapida", True)):
        return False
    limite = int(cfg.get("limite_fala_rapida", 400))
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


def _falar_windows(texto: str) -> None:
    global _motor_windows
    import pyttsx3

    _motor_windows = pyttsx3.init()
    _motor_windows.setProperty("rate", 165)
    _motor_windows.say(texto)
    _motor_windows.runAndWait()


def _tocar(audio: np.ndarray | None, taxa: int = TAXA) -> None:
    if audio is None or _pedido_de_parada.is_set():
        return
    import sounddevice as sd

    sd.play(np.asarray(audio, dtype=np.float32), samplerate=taxa, device=indice_saida())
    sd.wait()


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
    return parser.parse_args()


def main() -> int:
    args = _argumentos()
    if args.comparar:
        comparar_vozes()
        return 0
    texto = " ".join(args.texto) if args.texto else FRASES_DE_TESTE
    motor = "windows" if args.windows else None
    falar(texto, voz=args.voz, velocidade=args.velocidade, motor=motor)
    return 0


if __name__ == "__main__":
    sys.exit(main())
