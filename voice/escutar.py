"""Loop de voz: porteiro pelo nome Jarvis ou Ultron e conversa com o cérebro."""

from __future__ import annotations

import re
import sys
import threading
import time

import numpy as np

from voice import (
    casa_fala,
    conversa,
    corrigir_transcricao,
    falar,
    frases_jarvis,
    ouvir,
    respostas_rapidas,
    revisar_transcricao,
    som_pensando,
)
from voice.briefing_fala import tratar_bom_dia as _tratar_bom_dia
from voice.dispositivos import nome_entrada  # noqa: F401 — o loop_voz lê este nome
from voice.legenda import arquivo_legenda, mostrar_metricas  # noqa: F401
from voice.legenda import mostrar as legenda


def normalizar(texto: str) -> str:
    limpo = texto.lower().strip()
    limpo = re.sub(r"[^\w\s]", " ", limpo, flags=re.UNICODE)
    return re.sub(r"\s+", " ", limpo).strip()


def pede_bom_dia(texto_normalizado: str) -> bool:
    compacto = texto_normalizado.replace(" ", "")
    return "bom dia" in texto_normalizado or "bomdia" in compacto


def pede_parar(texto_normalizado: str) -> bool:
    return texto_normalizado in {
        "para",
        "pare",
        "cancelar",
        "cancela",
        "chega",
        "silencio",
        "calar",
        "cala",
        "jarvis para",
        "jarvis pare",
    }


def tratar_bom_dia() -> None:
    _tratar_bom_dia(_falar_aguarde_curto)


def _falar_aguarde_curto(frase: str) -> None:
    """Confirma o pedido em voz rápida enquanto o agente prepara a resposta."""
    falar.falar(frase, rapido=True)


def _falar_com_metricas(
    texto: str,
    *,
    tempo_ouvir: float,
    inicio_total: float,
    tempo_ia: float,
    quem: str = "JARVIS",
) -> None:
    inicio_voz = time.perf_counter()
    limpo = falar.preparar_texto(texto)
    falar.falar(
        limpo or texto,
        rapido=None,
        mostrar_legenda=False,
        quem=quem.strip().lower() or "jarvis",
    )
    tempo_voz = time.perf_counter() - inicio_voz
    mostrar_metricas(
        tempo_ia,
        tempo_voz,
        tempo_ouvir,
        time.perf_counter() - inicio_total,
    )


def _falar_local(
    resposta: str,
    historico: list[dict[str, str]],
    *,
    tempo_ouvir: float,
    inicio_total: float,
    tempo_ia: float,
) -> list[dict[str, str]]:
    print("(atalho local)")
    legenda("JARVIS", resposta)
    _falar_com_metricas(
        resposta,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
        tempo_ia=tempo_ia,
    )
    return historico


def responder_pergunta(
    pergunta: str,
    historico: list[dict[str, str]],
    *,
    tempo_ouvir: float,
    inicio_total: float,
) -> list[dict[str, str]]:
    pronto = threading.Event()

    def aviso_se_demorar() -> None:
        if not pronto.wait(12.0):
            _falar_aguarde_curto(frases_jarvis.aviso_ollama_demorado())

    thread = threading.Thread(target=aviso_se_demorar, daemon=True)
    thread.start()
    som_pensando.iniciar()
    inicio_ia = time.perf_counter()
    try:
        resposta, diagnostico, modelo, caiu_no_leve = conversa.responder(pergunta, historico)
    finally:
        som_pensando.parar()
    tempo_ia = time.perf_counter() - inicio_ia
    pronto.set()
    thread.join(timeout=0.1)
    if not resposta:
        emergencia = respostas_rapidas.emergencia_relogio(pergunta)
        if emergencia:
            print("(relógio de emergência — modelo indisponível)")
            resposta = emergencia
        else:
            legenda("JARVIS", diagnostico or "Não consegui responder agora.")
            _falar_com_metricas(
                diagnostico or "Não consegui responder agora.",
                tempo_ouvir=tempo_ouvir,
                inicio_total=inicio_total,
                tempo_ia=tempo_ia,
            )
            return historico
    if caiu_no_leve:
        print(f"(modelo leve {modelo} — menos RAM e CPU)")
    legenda("JARVIS", resposta)
    _falar_com_metricas(
        resposta,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
        tempo_ia=tempo_ia,
    )
    return conversa.anexar_troca(historico, pergunta, resposta)


def processar_fala(
    texto: str,
    historico: list[dict[str, str]],
    *,
    tempo_ouvir: float,
    inicio_total: float,
) -> list[dict[str, str]]:
    limpo = texto.strip()
    if not limpo:
        return historico
    norm = normalizar(limpo)
    if pede_parar(norm):
        casa_fala.limpar_pendente()
        falar.interromper()
        return historico
    if casa_fala.tem_pendente():
        print("(casa — confirmação pendente)")
        inicio_ia = time.perf_counter()
        resposta = casa_fala.fala_para_loop(limpo)
        return _falar_local(
            resposta,
            historico,
            tempo_ouvir=tempo_ouvir,
            inicio_total=inicio_total,
            tempo_ia=time.perf_counter() - inicio_ia,
        )
    if pede_bom_dia(norm):
        tratar_bom_dia()
        return historico
    return responder_pergunta(
        limpo,
        historico,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
    )


def processar_audio(
    audio: np.ndarray,
    historico: list[dict[str, str]],
) -> list[dict[str, str]]:
    inicio_total = time.perf_counter()
    if audio.size == 0:
        return historico
    ouvir.diagnosticar(audio)
    inicio_stt = time.perf_counter()
    texto = ouvir.transcrever(audio)
    tempo_ouvir = time.perf_counter() - inicio_stt
    if not texto:
        print("(nada reconhecido)")
        return historico
    original = texto
    texto, nota_correcao = corrigir_transcricao.aplicar(texto)
    if revisar_transcricao.precisa_revisao_llm(texto):
        print("(revisando o que você disse no modelo leve...)")
        som_pensando.iniciar()
        try:
            revisado = revisar_transcricao.corrigir_com_ollama(texto)
        finally:
            som_pensando.parar()
        if revisado.strip() and revisado.strip() != texto.strip():
            print(f'(Transcrição revisada: "{revisado}")')
            texto = revisado.strip()
            nota_correcao = nota_correcao or "revisão Ollama"
    legenda("VOCÊ", texto)
    if nota_correcao or texto != original.strip():
        print(f'(Entendido como: "{texto}")')
    return processar_fala(
        texto,
        historico,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
    )


def gravar_uma_vez() -> np.ndarray:
    from voice.loop_voz import gravar_uma_vez as gravar

    return gravar()


def _texto_ajuda_gravacao() -> str:
    from voice.loop_voz import texto_ajuda_gravacao

    return texto_ajuda_gravacao()


def loop_apertar_para_falar() -> None:
    from voice.loop_voz import executar_loop

    executar_loop()


def main() -> int:
    loop_apertar_para_falar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
