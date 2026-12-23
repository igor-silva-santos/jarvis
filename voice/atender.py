"""Atende uma captura só depois do porteiro liberar Jarvis ou Ultron."""

from __future__ import annotations

import time

import numpy as np

from voice.porteiro import Porteiro, frase_pronto


def _refinar(texto: str) -> str:
    from voice import corrigir_transcricao, revisar_transcricao, som_pensando
    from voice.escutar import legenda

    original = texto
    texto, nota = corrigir_transcricao.aplicar(texto)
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
            nota = nota or "revisão Ollama"
    if nota or texto != original.strip():
        print(f'(Entendido como: "{texto}")')
        legenda("VOCÊ", texto)
    return texto


def _pede_parar(texto: str) -> bool:
    from voice.escutar import normalizar, pede_parar

    return pede_parar(normalizar(texto))


def _falar_e_medir(
    quem: str,
    texto: str,
    *,
    tempo_ouvir: float,
    inicio_total: float,
    tempo_ia: float,
) -> None:
    from voice.escutar import _falar_com_metricas, legenda

    legenda(quem, texto)
    _falar_com_metricas(
        texto,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
        tempo_ia=tempo_ia,
        quem=quem,
    )


def atender_captura(
    audio: np.ndarray,
    historico: list[dict[str, str]],
    porteiro: Porteiro,
) -> list[dict[str, str]]:
    from voice import cerebros, conversa, escutar, ouvir, som_pensando

    inicio_total = time.perf_counter()
    if audio.size == 0:
        return historico
    ouvir.diagnosticar(audio)
    inicio_stt = time.perf_counter()
    bruto = ouvir.transcrever(audio)
    tempo_ouvir = time.perf_counter() - inicio_stt
    if not bruto:
        print("(nada reconhecido)")
        return historico
    escutar.legenda("VOCÊ", bruto)
    decisao = porteiro.decidir(bruto)
    if decisao.acao == "ignorar":
        print("(sem o nome Jarvis ou Ultron — ignorado)")
        return historico
    if decisao.acao == "acordar":
        pronto = frase_pronto(decisao.cerebro)
        print(f"(nome {decisao.cerebro or 'jarvis'} ouvido — pode falar o pedido)")
        escutar.legenda(decisao.cerebro.upper() or "JARVIS", pronto)
        escutar.falar.falar(pronto, rapido=True, mostrar_legenda=False)
        return historico
    if _pede_parar(decisao.comando):
        escutar.falar.interromper()
        return historico
    texto = _refinar(decisao.comando)
    cerebro = decisao.cerebro or "jarvis"
    from voice import youtube_music

    local = youtube_music.tratar(texto)
    if local is not None:
        print("(abrindo busca no YouTube Music)")
        _falar_e_medir(
            cerebro.upper(),
            local,
            tempo_ouvir=tempo_ouvir,
            inicio_total=inicio_total,
            tempo_ia=0.0,
        )
        return conversa.anexar_troca(historico, texto, local)
    print(f"(encaminhando ao {cerebros.nome_falado(cerebro)})")
    som_pensando.iniciar()
    inicio_ia = time.perf_counter()
    try:
        resposta, diagnostico = cerebros.perguntar(cerebro, texto, historico)
    finally:
        som_pensando.parar()
    tempo_ia = time.perf_counter() - inicio_ia
    falado = resposta or diagnostico or "Não consegui falar com o cérebro agora."
    _falar_e_medir(
        cerebro.upper(),
        falado,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
        tempo_ia=tempo_ia,
    )
    if not resposta:
        return historico
    return conversa.anexar_troca(historico, texto, resposta)
