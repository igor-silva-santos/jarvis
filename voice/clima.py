"""Consulta o tempo atual e a previsão diária para uma cidade."""

from __future__ import annotations

import json
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache
from typing import Any

_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST = "https://api.open-meteo.com/v1/forecast"
_ALIAS_CIDADES = {
    "taxituba": "Taquarituba",
    "taquituba": "Taquarituba",
    "taquacetuba": "Taquarituba",
    "taquaracetuba": "Taquarituba",
    "taqua rituba": "Taquarituba",
    "taquarituba": "Taquarituba",
    "taquarytuba": "Taquarituba",
}
_CODIGOS_TEMPO = {
    0: "céu limpo",
    1: "predominantemente limpo",
    2: "parcialmente nublado",
    3: "nublado",
    45: "neblina",
    48: "neblina",
    51: "garoa fraca",
    53: "garoa moderada",
    55: "garoa forte",
    61: "chuva fraca",
    63: "chuva moderada",
    65: "chuva forte",
    71: "neve fraca",
    73: "neve moderada",
    75: "neve forte",
    80: "pancadas fracas de chuva",
    81: "pancadas de chuva",
    82: "pancadas fortes de chuva",
    95: "trovoadas",
    96: "trovoadas com granizo",
    99: "trovoadas com granizo forte",
}


def normalizar(texto: str) -> str:
    sem_acentos = "".join(
        letra
        for letra in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(letra) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem_acentos)).strip()


def nome_cidade(cidade: str) -> str:
    """Aceita o nome falado ou variantes comuns do Whisper."""
    chave = normalizar(cidade)
    if not chave:
        return ""
    return _ALIAS_CIDADES.get(chave, cidade.strip())


def e_pergunta(texto: str) -> bool:
    norm = normalizar(texto)
    if re.search(r"\b(clima|previsao|chuva|chover)\b", norm):
        return True
    return bool(re.search(r"\btempo\b.*\b(hoje|amanha|agora|em|no|na|de|do|da)\b", norm))


def responder(texto: str) -> str:
    cidade = _extrair_cidade(texto)
    if not cidade:
        return "Qual cidade devo consultar, senhor?"
    try:
        local = _geocodificar(cidade)
        if local is None:
            return f"Não encontrei {cidade}, senhor."
        dados = _buscar(_url(_FORECAST, _parametros_previsao(local)))
    except (OSError, TimeoutError, ValueError, KeyError, TypeError):
        return "Não consegui consultar o clima agora, senhor."
    return _formatar(local, dados)


def _extrair_cidade(texto: str) -> str | None:
    norm = normalizar(texto)
    padrao = r"\b(?:clima|tempo|previsao|chuva|chover)\b.*?\b(?:em|no|na|de|do|da)\s+(.+)$"
    encontro = re.search(padrao, norm)
    if not encontro:
        return None
    cidade = re.sub(r"\b(hoje|amanha|agora|por favor|senhor|jarvis)\b", "", encontro[1])
    cidade = re.sub(r"\s+", " ", cidade).strip()
    if not cidade:
        return None
    return _ALIAS_CIDADES.get(cidade, cidade.title())


@lru_cache(maxsize=32)
def _geocodificar(cidade: str) -> dict[str, Any] | None:
    parametros = urllib.parse.urlencode(
        {"name": cidade, "count": 5, "language": "pt", "format": "json", "countryCode": "BR"}
    )
    dados = _buscar(f"{_GEOCODING}?{parametros}")
    resultados = dados.get("results") or []
    if not resultados:
        return None
    escolhido = next(
        (item for item in resultados if item.get("country_code") == "BR"), resultados[0]
    )
    escolhido["exibicao"] = ", ".join(
        parte for parte in (escolhido.get("name"), escolhido.get("admin1")) if parte
    )
    return escolhido


def _parametros_previsao(local: dict[str, Any]) -> str:
    parametros = urllib.parse.urlencode(
        {
            "latitude": local["latitude"],
            "longitude": local["longitude"],
            "current": "temperature_2m,weather_code",
            "daily": "temperature_2m_min,temperature_2m_max,precipitation_probability_max",
            "forecast_days": 1,
            "timezone": "auto",
        }
    )
    return f"{_FORECAST}?{parametros}"


def _buscar(url: str) -> dict[str, Any]:
    pedido = urllib.request.Request(url, headers={"User-Agent": "jarvis-casa/0.1"})
    with urllib.request.urlopen(pedido, timeout=4.0) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def _url(base: str, parametros: str) -> str:
    return f"{base}?{parametros}"


def _formatar(local: dict[str, Any], dados: dict[str, Any]) -> str:
    atual = dados["current"]
    dia = dados["daily"]
    codigo = int(atual.get("weather_code", -1))
    descricao = _CODIGOS_TEMPO.get(codigo, "condições variáveis")
    graus = _numero(atual.get("temperature_2m"))
    minima = _numero((dia.get("temperature_2m_min") or [None])[0])
    maxima = _numero((dia.get("temperature_2m_max") or [None])[0])
    chuva = _numero((dia.get("precipitation_probability_max") or [None])[0])
    cidade = str(local.get("exibicao") or local.get("name") or "essa cidade")
    return (
        f"Em {cidade}, agora está {descricao}, com {_extenso(graus)} graus. "
        f"Hoje, mínima de {_extenso(minima)} e máxima de {_extenso(maxima)} graus, "
        f"com {_extenso(chuva)} por cento de chance de chuva, senhor."
    )


def _numero(valor: object) -> int:
    try:
        return round(float(valor))
    except (TypeError, ValueError):
        return 0


def _extenso(valor: int) -> str:
    try:
        from num2words import num2words

        return num2words(valor, lang="pt_BR")
    except Exception:
        return str(valor)
