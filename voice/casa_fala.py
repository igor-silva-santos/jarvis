"""Decide se a frase é da casa e, se for crítica, pede confirmação."""

from __future__ import annotations

from voice import casa, intencao_casa

_pendente: str | None = None

_PEDIDO_CONFIRMA = (
    "Senhor, isso mexe em porta, fechadura, portão, garagem ou alarme. "
    "Diga confirmo para eu seguir, ou cancelar para desistir."
)
_CANCELOU = "Como desejar, senhor. Não mexi em nada."
_AINDA_PENDENTE = "Ainda aguardo a sua confirmação, senhor. Diga confirmo ou cancelar."


def tem_pendente() -> bool:
    return _pendente is not None


def limpar_pendente() -> None:
    global _pendente
    _pendente = None


def e_da_casa(texto: str) -> bool:
    return intencao_casa.classificar(texto) != "nenhuma"


def fala_para_loop(texto: str) -> str:
    return tratar(texto) or "Não consegui falar com a casa agora, senhor."


def tratar(texto: str) -> str | None:
    """Devolve a fala da casa, ou None se a frase não for da casa."""
    global _pendente
    if _pendente is not None:
        return _tratar_pendente(texto)
    tipo = intencao_casa.classificar(texto)
    if tipo == "nenhuma":
        return None
    if tipo == "critica":
        _pendente = texto
        return _PEDIDO_CONFIRMA
    fala, diagnostico = casa.processar(texto)
    return fala or diagnostico


def _tratar_pendente(texto: str) -> str:
    global _pendente
    if intencao_casa.pede_recusa(texto):
        limpar_pendente()
        return _CANCELOU
    if not intencao_casa.pede_confirmacao(texto):
        return _AINDA_PENDENTE
    frase = _pendente or ""
    limpar_pendente()
    fala, diagnostico = casa.processar(frase)
    return fala or diagnostico
