"""Porteiro: espera o nome Jarvis ou Ultron e escolhe o cérebro."""

from __future__ import annotations

import re
import time
import unicodedata
from dataclasses import dataclass

JANELA_ATIVA_S = 10.0
FRASE_PRONTO = "Pois não, senhor."
FRASE_PRONTO_ULTRON = "Pronto."

_JARVIS = (
    "jarvis",
    "jervis",
    "jarves",
    "javes",
    "jarviz",
    "jarvys",
    "gervis",
    "gerbis",
    "diarvis",
    "charvis",
)
_ULTRON = (
    "ultron",
    "ultrum",
    "ultrao",
    "utron",
    "otron",
    "altron",
    "wtron",
    "outron",
)
_JARVIS_RE = re.compile(r"\b(?:" + "|".join(dict.fromkeys(_JARVIS)) + r")\b")
_ULTRON_RE = re.compile(r"\b(?:" + "|".join(dict.fromkeys(_ULTRON)) + r")\b")
_NOMES_RE = re.compile(
    r"\b(?:" + "|".join(dict.fromkeys((*_JARVIS, *_ULTRON))) + r")\b",
    flags=re.IGNORECASE,
)
_CORTESIA = re.compile(r"\b(oi|ola|ei|hey|ok|eai|e ai)\b")
_CORTESIA_INICIO = re.compile(r"^(?:oi|ola|ei|hey|ok|eai|e ai)\s+")
_ULTRON_INICIO = re.compile(
    r"^(?:outro um|outro 1|" + "|".join(dict.fromkeys(_ULTRON)) + r")\b"
)
_OUTRO_PEDIDO = re.compile(
    r"^outro\s+(?=(?:que|qual|quem|como|quando|onde|hora|horas)\b)"
)
_PREFIXO_ORIGINAL = re.compile(
    r"^\s*(?:(?:oi|olá|ola|ei|hey|ok)[,!\s]+)?(?:"
    r"outro\s+um|outro\s+1|"
    r"outron|ultron|ultrum|ultra[oó]|utron|otron|altron|wtron"
    r")\b[\s,.:;!?¡¿-]*",
    flags=re.IGNORECASE,
)
_PREFIXO_OUTRO_ORIGINAL = re.compile(
    r"^\s*outro\s+(?=(?:que|qual|quem|como|quando|onde|hora|horas)\b)",
    flags=re.IGNORECASE,
)


def _sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


def normalizar(texto: str) -> str:
    limpo = _sem_acento(texto.lower())
    limpo = re.sub(r"[^\w\s]", " ", limpo)
    return re.sub(r"\s+", " ", limpo).strip()


def _resto_sem_cortesia(norm: str) -> str:
    return _CORTESIA_INICIO.sub("", norm).strip()


def _ultron_no_inicio(norm: str) -> bool:
    resto = _resto_sem_cortesia(norm)
    return bool(_ULTRON_INICIO.match(resto) or _OUTRO_PEDIDO.match(resto))


def identificar_cerebro(texto: str) -> str:
    """Devolve jarvis, ultron ou vazio, pelo primeiro nome ouvido."""
    norm = normalizar(texto)
    jarvis = _JARVIS_RE.search(norm)
    ultron = _ULTRON_RE.search(norm)
    inicio_ultron = _ultron_no_inicio(norm)
    if jarvis and (ultron or inicio_ultron):
        inicio = ultron.start() if ultron else 0
        return "jarvis" if jarvis.start() <= inicio else "ultron"
    if jarvis:
        return "jarvis"
    if ultron or inicio_ultron:
        return "ultron"
    return ""


def contem_nome(texto: str) -> bool:
    return bool(identificar_cerebro(texto))


def extrair_comando(texto: str) -> str:
    """Tira o nome e a pontuação das pontas; o resto segue para o cérebro."""
    norm = normalizar(texto)
    resto = _resto_sem_cortesia(norm)
    if _ULTRON_INICIO.match(resto):
        resto = _ULTRON_INICIO.sub(" ", resto, count=1)
    elif _OUTRO_PEDIDO.match(resto):
        resto = _OUTRO_PEDIDO.sub(" ", resto, count=1)
    sem_nome = _JARVIS_RE.sub(" ", resto)
    sem_nome = _ULTRON_RE.sub(" ", sem_nome)
    return re.sub(r"\s+", " ", sem_nome).strip()


def comando_preservado(texto: str) -> str:
    """Tira o nome do texto original, mantendo acentos do pedido."""
    sem_nome = texto.strip()
    if identificar_cerebro(texto) == "ultron":
        cortado = _PREFIXO_ORIGINAL.sub("", sem_nome, count=1)
        if cortado == sem_nome:
            cortado = _PREFIXO_OUTRO_ORIGINAL.sub("", sem_nome, count=1)
        sem_nome = cortado
    sem_nome = _NOMES_RE.sub(" ", sem_nome)
    sem_nome = re.sub(r"^[\s,.:;!?¡¿-]+", "", sem_nome)
    sem_nome = re.sub(r"[\s,.:;!?¡¿-]+$", "", sem_nome)
    return re.sub(r"\s+", " ", sem_nome).strip()


def so_o_nome(texto: str) -> bool:
    if not contem_nome(texto):
        return False
    resto = _CORTESIA.sub(" ", extrair_comando(texto))
    return re.sub(r"\s+", " ", resto).strip() == ""


def frase_pronto(cerebro: str) -> str:
    if cerebro == "ultron":
        return FRASE_PRONTO_ULTRON
    return FRASE_PRONTO


@dataclass(frozen=True)
class Decisao:
    acao: str
    comando: str
    cerebro: str = ""


class Porteiro:
    def __init__(self, janela_s: float = JANELA_ATIVA_S) -> None:
        self.janela_s = janela_s
        self._ativo_ate = 0.0
        self._cerebro = ""

    def ativo(self, agora: float | None = None) -> bool:
        instante = time.monotonic() if agora is None else agora
        return instante < self._ativo_ate

    def cerebro_ativo(self) -> str:
        return self._cerebro

    def abrir(self, agora: float | None = None, cerebro: str = "") -> None:
        instante = time.monotonic() if agora is None else agora
        self._ativo_ate = instante + self.janela_s
        if cerebro:
            self._cerebro = cerebro

    def fechar(self) -> None:
        self._ativo_ate = 0.0
        self._cerebro = ""

    def decidir(self, texto: str, agora: float | None = None) -> Decisao:
        """ignorar, acordar ou atender, conforme o nome e a janela ativa."""
        bruto = texto.strip()
        if not bruto:
            return Decisao("ignorar", "")
        chamado = identificar_cerebro(bruto)
        if self.ativo(agora):
            cerebro = chamado or self._cerebro or "jarvis"
            if so_o_nome(bruto):
                self.abrir(agora, cerebro)
                return Decisao("acordar", "", cerebro)
            comando = comando_preservado(bruto) if chamado else bruto
            if not comando:
                self.abrir(agora, cerebro)
                return Decisao("acordar", "", cerebro)
            self.fechar()
            return Decisao("atender", comando, cerebro)
        if not chamado:
            return Decisao("ignorar", "")
        if so_o_nome(bruto):
            self.abrir(agora, chamado)
            return Decisao("acordar", "", chamado)
        self.fechar()
        return Decisao("atender", comando_preservado(bruto), chamado)
