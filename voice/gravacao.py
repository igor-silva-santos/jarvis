"""Gravação pelo microfone: espera a fala, para no silêncio e apara o áudio."""

from __future__ import annotations

import numpy as np

from voice.config_audio import carregar as carregar_audio
from voice.dispositivos import indice_entrada, nome_entrada

TAXA = 16000
LIMIAR_SILENCIO = 0.008
PRE_ROLL_BLOCOS = 5
MINIMO_FALA_S = 0.85
SILENCIO_PADRAO_S = 1.7
HANGOVER_S = 0.28
EXTRA_FRASE_CURTA_S = 0.9


def nivel(audio: np.ndarray) -> float:
    if audio.size == 0:
        return 0.0
    return float(np.max(np.abs(audio)))


def energia(audio: np.ndarray) -> float:
    dados = np.asarray(audio, dtype=np.float32).reshape(-1)
    if dados.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(dados))))


def deve_parar_gravacao(
    *,
    total_segundos: float,
    comecou_falar: bool,
    silencio_segundos: float,
    max_segundos: float,
    silencio_limite: float,
    minimo_antes_parar: float = 2.0,
    espera_sem_voz: float = 45.0,
    desde_fala: float | None = None,
    fala_segundos: float = 99.0,
    minimo_fala: float = 0.0,
    silencio_extra_frase_curta: float = EXTRA_FRASE_CURTA_S,
) -> bool:
    if total_segundos >= max_segundos:
        return True
    relogio = total_segundos if desde_fala is None else desde_fala
    limite = silencio_limite
    if minimo_fala > 0.0 and fala_segundos < minimo_fala:
        limite = silencio_limite + silencio_extra_frase_curta
    if comecou_falar and relogio >= minimo_antes_parar and silencio_segundos >= limite:
        return True
    if total_segundos >= espera_sem_voz and not comecou_falar:
        return True
    return False


def _canais_entrada(entrada: int | None) -> int:
    import sounddevice as sd

    if entrada is None:
        return 1
    info = sd.query_devices(entrada)
    return max(1, min(int(info["max_input_channels"]), 2))


def _mono(audio: np.ndarray) -> np.ndarray:
    dados = np.asarray(audio, dtype=np.float32)
    if dados.ndim == 1:
        return dados.reshape(-1)
    return np.mean(dados, axis=1).astype(np.float32)


def _reamostrar(audio: np.ndarray, origem: int, destino: int) -> np.ndarray:
    if origem == destino or audio.size == 0:
        return audio
    dados = np.asarray(audio, dtype=np.float32).reshape(-1)
    if origem > destino:
        janela = max(1, int(round(origem / destino)))
        if janela > 1:
            nucleo = np.ones(janela, dtype=np.float32) / janela
            dados = np.convolve(dados, nucleo, mode="same").astype(np.float32)
    destino_n = max(1, int(round(dados.size * destino / origem)))
    origem_x = np.linspace(0.0, 1.0, num=dados.size, endpoint=False)
    destino_x = np.linspace(0.0, 1.0, num=destino_n, endpoint=False)
    return np.interp(destino_x, origem_x, dados).astype(np.float32)


def _ajustar_volume(audio: np.ndarray) -> np.ndarray:
    pico = nivel(audio)
    if pico < LIMIAR_SILENCIO or pico >= 0.2:
        return audio
    ganho = min(8.0, 0.25 / pico)
    return np.clip(audio * ganho, -1.0, 1.0).astype(np.float32)


def _taxa_nativa(entrada: int | None) -> int:
    import sounddevice as sd

    if entrada is None:
        return TAXA
    info = sd.query_devices(entrada)
    return max(1, int(info.get("default_samplerate") or TAXA))


def _gravar_na_taxa(
    segundos: float,
    taxa: int,
    entrada: int | None,
    canais: int,
) -> np.ndarray:
    import sounddevice as sd

    amostras = max(1, int(segundos * taxa))
    audio = sd.rec(
        amostras,
        samplerate=taxa,
        channels=canais,
        dtype="float32",
        device=entrada,
    )
    sd.wait()
    return _mono(audio)


def _gravar_bloco(
    segundos: float,
    taxa: int,
    entrada: int | None,
    canais: int,
) -> np.ndarray:
    import sounddevice as sd

    nativa = _taxa_nativa(entrada)
    try:
        if nativa != taxa:
            bruto = _gravar_na_taxa(segundos, nativa, entrada, canais)
            return _reamostrar(bruto, nativa, taxa)
        return _gravar_na_taxa(segundos, taxa, entrada, canais)
    except sd.PortAudioError:
        if nativa == taxa:
            raise
        bruto = _gravar_na_taxa(segundos, nativa, entrada, canais)
        return _reamostrar(bruto, nativa, taxa)


def preparar_para_whisper(audio: np.ndarray, taxa: int = TAXA) -> np.ndarray:
    """Acrescenta silêncio nas pontas e evita clipe curto demais para o Whisper."""
    dados = np.asarray(audio, dtype=np.float32).reshape(-1)
    if dados.size == 0:
        return dados
    margem = max(1, int(0.25 * taxa))
    padded = np.concatenate(
        [
            np.zeros(margem, dtype=np.float32),
            dados,
            np.zeros(margem, dtype=np.float32),
        ]
    )
    minimo = max(1, int(1.2 * taxa))
    if padded.size < minimo:
        padded = np.concatenate([padded, np.zeros(minimo - padded.size, dtype=np.float32)])
    return padded


def aparar_silencio(
    audio: np.ndarray,
    *,
    taxa: int = TAXA,
    limiar: float = 0.008,
    margem_s: float = 0.35,
) -> np.ndarray:
    dados = np.asarray(audio, dtype=np.float32).reshape(-1)
    if dados.size == 0:
        return dados
    ativos = np.where(np.abs(dados) >= limiar)[0]
    if ativos.size == 0:
        return dados
    margem = max(1, int(margem_s * taxa))
    inicio = max(0, int(ativos[0]) - margem)
    fim = min(dados.size, int(ativos[-1]) + margem)
    aparado = dados[inicio:fim]
    # Fala alta não pode virar um clique curto: o Whisper devolveria vazio.
    minimo = max(1, int(0.8 * taxa))
    if aparado.size < minimo and dados.size >= minimo and nivel(dados) >= 0.04:
        return dados
    return aparado


def gravar(segundos: float, taxa: int = TAXA) -> np.ndarray:
    entrada = indice_entrada()
    nome = nome_entrada(entrada)
    canais = _canais_entrada(entrada)
    print(f"Microfone [{entrada}] {nome}")
    print(f"Gravando {segundos:.0f} s — fale agora.")
    return _ajustar_volume(_gravar_bloco(segundos, taxa, entrada, canais))


def _bloco_parece_fala(pedaco: np.ndarray, limiar_fala: float, ruido: float) -> bool:
    piso = max(limiar_fala, ruido * 3.2)
    pico_min = max(limiar_fala * 2.5, 0.02, ruido * 4.0)
    return energia(pedaco) >= piso or nivel(pedaco) >= pico_min


def gravar_ate_silencio(
    *,
    max_segundos: float = 28.0,
    silencio_limite: float = SILENCIO_PADRAO_S,
    limiar_fala: float = 0.006,
    bloco_segundos: float = 0.12,
    taxa: int = TAXA,
    espera_sem_voz: float = 45.0,
) -> np.ndarray:
    from voice.captura import abrir_fluxo

    entrada = indice_entrada()
    canais = _canais_entrada(entrada)
    fluxo = abrir_fluxo(entrada, bloco_segundos)
    taxa_captura = fluxo.taxa_nativa if fluxo is not None else taxa
    partes: list[np.ndarray] = []
    pre_roll: list[np.ndarray] = []
    total = 0.0
    silencio = 0.0
    desde_fala = 0.0
    fala_segundos = 0.0
    hangover = 0.0
    ruido = 0.0
    blocos_ruido = 0
    comecou = False
    try:
        while not deve_parar_gravacao(
            total_segundos=total,
            comecou_falar=comecou,
            silencio_segundos=silencio,
            max_segundos=max_segundos,
            silencio_limite=silencio_limite,
            espera_sem_voz=espera_sem_voz,
            desde_fala=desde_fala,
            fala_segundos=fala_segundos,
            minimo_fala=MINIMO_FALA_S,
        ):
            if fluxo is not None:
                pedaco = fluxo.ler()
            else:
                pedaco = _gravar_bloco(bloco_segundos, taxa_captura, entrada, canais)
            if pedaco.size == 0:
                break
            duracao = pedaco.size / max(taxa_captura, 1)
            total += duracao
            falou = _bloco_parece_fala(pedaco, limiar_fala, ruido if not comecou else 0.0)
            if not comecou:
                if not falou:
                    blocos_ruido += 1
                    ruido = ((ruido * (blocos_ruido - 1)) + energia(pedaco)) / blocos_ruido
                pre_roll.append(pedaco)
                if len(pre_roll) > PRE_ROLL_BLOCOS:
                    pre_roll.pop(0)
                if falou:
                    comecou = True
                    partes.extend(pre_roll)
                    silencio = 0.0
                    desde_fala = duracao * len(pre_roll)
                    fala_segundos = duracao
                    hangover = HANGOVER_S
                continue
            partes.append(pedaco)
            desde_fala += duracao
            if falou:
                silencio = 0.0
                hangover = HANGOVER_S
                fala_segundos += duracao
            elif hangover > 0.0:
                hangover -= duracao
                fala_segundos += duracao
            else:
                silencio += duracao
    finally:
        if fluxo is not None:
            fluxo.fechar()
    if not comecou or not partes:
        return np.zeros(0, dtype=np.float32)
    junto = np.concatenate(partes)
    if taxa_captura != taxa:
        junto = _reamostrar(junto, taxa_captura, taxa)
    junto = _ajustar_volume(junto)
    return aparar_silencio(junto, taxa=taxa, limiar=max(0.004, limiar_fala * 0.6))


def realcar_fala(audio: np.ndarray) -> np.ndarray:
    """Sobe o pico para o Whisper ouvir melhor, sem estourar o clipe."""
    dados = np.asarray(audio, dtype=np.float32).reshape(-1)
    pico = nivel(dados)
    if pico < 0.04 or pico >= 0.85:
        return dados
    return np.clip(dados * (0.90 / pico), -1.0, 1.0).astype(np.float32)


def gravar_automatico(*, espera_sem_voz: float | None = None) -> np.ndarray:
    cfg = carregar_audio()
    modo = str(cfg.get("modo_gravacao", "silencio")).lower()
    if modo == "fixo":
        return gravar(float(cfg.get("segundos_gravacao", 12)))
    espera = (
        float(cfg.get("gravacao_espera_sem_voz", 45))
        if espera_sem_voz is None
        else float(espera_sem_voz)
    )
    return gravar_ate_silencio(
        max_segundos=float(cfg.get("gravacao_max_segundos", 28)),
        silencio_limite=float(cfg.get("gravacao_silencio_segundos", SILENCIO_PADRAO_S)),
        limiar_fala=float(cfg.get("gravacao_limiar_fala", 0.006)),
        espera_sem_voz=espera,
    )
