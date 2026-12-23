"""Ajusta erros comuns do Whisper em comandos de voz curtos."""

from __future__ import annotations

import re
import unicodedata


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
    # Evita converter palavras válidas em pedidos de hora.
    return norm in {
        "que ora sao",
        "qua hora sao",
        "horas sao",
        "que hora sao",
        "que hora e",
        "que oracao",
        "que oracao sao",
    }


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
        # Só inserir o artigo no caso inequívoco já coberto: República.
        # Nomes próprios de pessoas/imperadores (ex.: Dom Pedro, Napoleão)
        # não recebem "a" por esta heurística.
        corrigido = re.sub(
            r"(?<!a )\bproclamou\s+(?=rep[uú]blica\b)",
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


def _corrigir_cidades(texto: str) -> tuple[str, str | None]:
    padrao = (
        r"\b(?:t[áa]xituba|taquituba|taquacetuba|taquaracetuba|"
        r"taqua\s*rituba|taquar[iy]tuba)\b"
    )
    if not re.search(padrao, texto, flags=re.IGNORECASE):
        return texto, None
    return re.sub(padrao, "Taquarituba", texto, flags=re.IGNORECASE), "Taquarituba"


_ATALHOS = (
    (r"\bque horas sao\b", "que horas são"),
    (r"\bque ora sao\b", "que horas são"),
    (r"\bque horas e\b", "que horas são"),
    (r"\babre o crome\b", "abre o chrome"),
    (r"\babre o cromo\b", "abre o chrome"),
    (r"\babrir o crome\b", "abrir o chrome"),
    (r"\bproxima musica\b", "próxima música"),
    (r"\bproxim a musica\b", "próxima música"),
    (r"\bpausa a musica\b", "pausa a música"),
)


def _aplicar_atalhos(texto: str) -> tuple[str, str | None]:
    saida = texto
    notas: list[str] = []
    for padrao, troca in _ATALHOS:
        if not re.search(padrao, _normalizar(saida)):
            continue
        novo = re.sub(padrao, troca, _normalizar(saida), count=1)
        if novo != _normalizar(saida):
            saida = novo
            notas.append(troca)
    if notas:
        return saida, "ajuste: " + ", ".join(notas)
    return texto, None


def aplicar(texto: str) -> tuple[str, str | None]:
    """Devolve (texto para o loop, nota curta se houve correção)."""
    bruto = texto.strip()
    if not bruto:
        return bruto, None
    bruto = re.sub(r"^(jarvis|jervis|jarves|javes)[,:]?\s+", "", bruto, flags=re.IGNORECASE)
    bruto = re.sub(r"\s+(jarvis|jervis|jarves|javes)[.!?]?$", "", bruto, flags=re.IGNORECASE)
    norm = _normalizar(bruto)
    sem_nome = re.sub(r"^(jarvis|jervis|jarves|javes)\s+", "", norm).strip()
    hora_curta = {
        "que ora sao",
        "qua hora sao",
        "horas sao",
        "que hora sao",
        "que hora e",
        "que horas e",
        "que oracao",
        "que oracao sao",
        "que horas sao",
    }
    if norm in hora_curta or sem_nome in hora_curta:
        return "que horas são", "ouvi como horário"
    if (_parece_hora_errada(norm) or _parece_hora_errada(sem_nome)) and not re.search(
        r"\b(hora|horas)\b", norm
    ):
        return "que horas são", "ouvi como horário"
    if (
        _parece_data_errada(norm)
        and "que dia" not in norm
        and not re.search(r"\b(hora|horas|clima|tempo|previsao)\b", norm)
    ):
        return "que dia é hoje", "ouvi como data"
    bruto, nota_atalho = _aplicar_atalhos(bruto)
    bruto, nota_rep = _corrigir_republica_e_similares(bruto)
    bruto, nota_cidade = _corrigir_cidades(bruto)
    return bruto, nota_atalho or nota_rep or nota_cidade
