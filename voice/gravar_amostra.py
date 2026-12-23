"""Grava uns 30 s da sua voz para clonar no JARVIS. O arquivo fica fora do repositório."""

from __future__ import annotations

import argparse
import sys
import wave
from pathlib import Path

import numpy as np

from voice.gravacao import gravar, nivel
from voice.voz_clonada import caminho_amostra

TAXA = 22050
SEGUNDOS = 30.0
LIMIAR_BOM = 0.04
TEXTO_LEITURA = (
    "Bom dia. Eu sou o Igor e esta é a amostra da minha voz para o JARVIS. "
    "Hoje o céu está limpo, a casa está quieta e eu falo com calma, perto do microfone. "
    "Os números: um, dois, três, dez, cem, mil. "
    "Pergunto: que horas são? Onde está a chave? Pode repetir, por favor? "
    "A conta de luz vence amanhã. São vinte e dois de outubro. "
    "Obrigado. Até logo."
)


def salvar_wav(caminho: Path, audio: np.ndarray, taxa: int = TAXA) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(np.asarray(audio, dtype=np.float32).reshape(-1), -1.0, 1.0)
    ints = (pcm * 32767.0).astype(np.int16)
    with wave.open(str(caminho), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(int(taxa))
        arquivo.writeframes(ints.tobytes())


def gravar_amostra(
    segundos: float = SEGUNDOS,
    destino: Path | None = None,
    taxa: int = TAXA,
) -> Path:
    alvo = destino if destino is not None else caminho_amostra()
    print("Leia este texto em voz alta, sem pressa, no mesmo tom do dia a dia:")
    print()
    print(TEXTO_LEITURA)
    print()
    audio = gravar(float(segundos), taxa=taxa)
    if audio.size == 0 or nivel(audio) < 0.008:
        raise RuntimeError("Não entrou som. Confira o microfone em config/audio.yaml.")
    if nivel(audio) < LIMIAR_BOM:
        print("Aviso: o volume ficou baixo. Aproxime o microfone e grave de novo se puder.")
    salvar_wav(alvo, audio, taxa=taxa)
    duracao = audio.size / float(taxa)
    print(f"Amostra salva em {alvo} ({duracao:.1f} s).")
    print("O arquivo não entra no git. Para usar a voz clonada, em config/audio.yaml:")
    print("  motor: clone")
    print(f"  amostra_voz: {alvo}")
    return alvo


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Grava a amostra da voz clonada.")
    parser.add_argument("--segundos", type=float, default=SEGUNDOS)
    parser.add_argument("--saida", type=Path, default=None)
    return parser.parse_args()


def main() -> int:
    args = _argumentos()
    try:
        gravar_amostra(segundos=args.segundos, destino=args.saida)
    except Exception as erro:
        print(f"Não gravei a amostra: {erro}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
