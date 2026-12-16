"""Ajusta erros comuns do Whisper em comandos de voz curtos."""

from __future__ import annotations

import re
import unicodedata

# Palavras que já iniciam o objeto: nesses casos não falta artigo.
_ARTIGOS_E_LIGACOES = (
    "a|o|as|os|ao|à|às|aos|um|uma|uns|umas|"
    "de|da|do|das|dos|em|no|na|nos|nas|por|para|com|que|se|e|ou"
)


def _normalizar(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acento)).strip()


def _parece_hora_errada(norm: str) -> bool:
    if not norm or len(norm) > 40:
        return False
    if re.search(r"\b(hora|horas|horario|relogio)\b", norm):
        return True
    confusos = {
        "curacao",
        "coracao",
        "coacao",
        "curacão",
        "que hora sao",
        "que ora sao",
        "qua hora sao",
        "horas sao",
    }
    if norm in confusos:
        return True
    if re.match(r"^(cura|cor)[aã]?c", norm) and len(norm.split()) <= 3:
        return True
    if re.match(r"^que\s+or[ao]", norm):
        return True
    return False


def _parece_data_errada(norm: str) -> bool:
    if len(norm) > 50:
        return False
    return bool(re.search(r"\b(dia|data)\b", norm) and re.search(r"\b(hoje|agora)\b", norm))


def _corrigir_republica_e_similares(texto: str) -> tuple[str, str | None]:
    saida = texto
    notas: list[str] = []
    if re.search(r"\bmoa\s+rep", saida, flags=re.IGNORECASE):
        saida = re.sub(r"\bMoa\s+República\b", "a República", saida, flags=re.IGNORECASE)
        saida = re.sub(r"\bmoa\s+rep[uú]blica\b", "a república", saida, flags=re.IGNORECASE)
        notas.append("República")
    if re.search(r"\bquem\s+procuram\b", saida, flags=re.IGNORECASE) and re.search(
        r"rep[uú]blica|brasil", saida, flags=re.IGNORECASE
    ):
        saida = re.sub(r"\bprocuram\b", "proclamou", saida, flags=re.IGNORECASE)
        notas.append("proclamou")
    if re.search(r"\bquem\s+proclamou\b", saida, flags=re.IGNORECASE):
        corrigido = re.sub(
            rf"\bproclamou\s+(?!(?:{_ARTIGOS_E_LIGACOES})\b)",
            "proclamou a ",
            saida,
            count=1,
            flags=re.IGNORECASE,
        )
        if corrigido != saida:
            saida = corrigido
            notas.append("proclamou a")
    if notas:
        return saida, "ajuste: " + ", ".join(notas)
    return texto, None


def aplicar(texto: str) -> tuple[str, str | None]:
    """Devolve (texto para o loop, nota curta se houve correção)."""
    bruto = texto.strip()
    if not bruto:
        return bruto, None
    norm = _normalizar(bruto)
    if _parece_hora_errada(norm) and not re.search(r"\b(hora|horas)\b", norm):
        return "que horas são", "ouvi como horário"
    if _parece_data_errada(norm) and "que dia" not in norm:
        return "que dia é hoje", "ouvi como data"
    bruto, nota_rep = _corrigir_republica_e_similares(bruto)
    return bruto, nota_rep
