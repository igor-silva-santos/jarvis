"""Escolhe sozinho o microfone que capta som. Não pergunta."""

from __future__ import annotations

_PULAVEIS = (
    "mapeador de som",
    "driver de captura",
    "primary sound capture",
)
_RUINS = (
    "mixagem estéreo",
    "stereo mix",
    "line input",
    "line in",
    "mapeador de som",
    "driver de captura",
    "primary sound capture",
)
_rebuscou = False


def entrada_ruim(nome: str) -> bool:
    texto = nome.lower()
    return any(trecho in texto for trecho in _RUINS)


def entrada_preferida(nome: str) -> bool:
    return "fifine" in nome.lower()


def indices_para_medir(dispositivos: list, hosts: list | None = None) -> list[int]:
    todos: list[int] = []
    uteis: list[int] = []
    for indice, item in enumerate(dispositivos):
        if int(item["max_input_channels"]) <= 0:
            continue
        todos.append(indice)
        if not _pulavel(str(item["name"]), _host(item, hosts)):
            uteis.append(indice)
    return uteis or todos


def escolher_indice(
    medicoes: list[tuple[int, str, float | None]],
    atual: int | None = None,
) -> int | None:
    vivos = [item for item in medicoes if item[2] is not None]
    if not vivos:
        return atual
    atual_item = next((item for item in vivos if item[0] == atual), None)
    preferidos = [item for item in vivos if entrada_preferida(item[1])]
    if preferidos:
        melhor_pref = max(preferidos, key=_nota)
        if atual_item is None or not entrada_preferida(atual_item[1]):
            return melhor_pref[0]
        return atual
    melhor = max(vivos, key=_nota)
    if atual is None or melhor[0] == atual:
        return melhor[0]
    if atual_item is None:
        return melhor[0]
    if entrada_ruim(atual_item[1]) and not entrada_ruim(melhor[1]):
        return melhor[0]
    if melhor[2] >= max(0.0008, atual_item[2] * 3):
        return melhor[0]
    return atual


def usar_melhor(*, rebusca: bool = False) -> int | None:
    global _rebuscou
    from voice.dispositivos import definir_entrada, indice_entrada

    atual = indice_entrada()
    if rebusca and _rebuscou:
        return atual
    if rebusca:
        _rebuscou = True
    import sounddevice as sd

    dispositivos = list(sd.query_devices())
    hosts = list(sd.query_hostapis())
    medicoes = [
        (indice, str(dispositivos[indice]["name"]), _medir(indice))
        for indice in indices_para_medir(dispositivos, hosts)
    ]
    escolhido = escolher_indice(medicoes, atual)
    if escolhido is None or escolhido == atual:
        return atual if escolhido is None else escolhido
    nome = str(dispositivos[escolhido]["name"])
    definir_entrada(escolhido, nome_busca=nome)
    print(f"Microfone escolhido: {nome}")
    return escolhido


def _nota(item: tuple[int, str, float | None]) -> float:
    pico = item[2] or 0.0
    if entrada_ruim(item[1]):
        return pico - 0.0004
    return pico


def _host(item: dict, hosts: list | None) -> str:
    if not hosts or "hostapi" not in item:
        return ""
    return str(hosts[int(item["hostapi"])]["name"])


def _pulavel(nome: str, host: str) -> bool:
    if "WDM-KS" in host:
        return True
    texto = nome.lower()
    return any(trecho in texto for trecho in _PULAVEIS)


def _medir(indice: int) -> float | None:
    import numpy as np
    import sounddevice as sd

    try:
        info = sd.query_devices(indice)
        canais = max(1, min(int(info["max_input_channels"]), 2))
        audio = _gravar(sd, indice, canais, 16000)
        if audio is None:
            taxa = max(1, int(info.get("default_samplerate") or 16000))
            if taxa == 16000:
                return None
            audio = _gravar(sd, indice, canais, taxa)
        if audio is None:
            return None
        dados = np.asarray(audio, dtype=np.float32)
        if dados.ndim > 1:
            dados = np.mean(dados, axis=1)
        if dados.size == 0:
            return 0.0
        return float(np.max(np.abs(dados)))
    except Exception:
        return None


def _gravar(sd, indice: int, canais: int, taxa: int):
    try:
        audio = sd.rec(
            max(1, int(0.18 * taxa)),
            samplerate=taxa,
            channels=canais,
            dtype="float32",
            device=indice,
        )
        sd.wait()
        return audio
    except Exception:
        sd.stop()
        return None
