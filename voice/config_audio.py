"""Lê e grava config/audio.yaml (dispositivos, voz e velocidade)."""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "config" / "audio.yaml"
VOZES_KOKORO = ("pm_alex", "pm_santa", "pf_dora")
PADROES = {
    "voz": "pm_santa",
    "velocidade": 0.92,
    "motor": "kokoro",
    "fala_rapida": True,
    "limite_fala_rapida": 280,
    "whisper_model": "small",
    "whisper_dispositivo": "cpu",
    "som_pensando": True,
    "volume_som_pensando": 0.07,
    "modo_gravacao": "silencio",
    "segundos_gravacao": 12,
    "gravacao_max_segundos": 28,
    "gravacao_silencio_segundos": 1.7,
    "gravacao_limiar_fala": 0.006,
    "gravacao_espera_sem_voz": 45,
    "amostra_voz": "",
    "clone_idioma": "pt",
    "clone_dispositivo": "cpu",
    "clone_velocidade": 1.0,
}
_CHAVES_BOOL = {"fala_rapida", "som_pensando"}
_CHAVES_FLOAT = {
    "velocidade",
    "volume_som_pensando",
    "segundos_gravacao",
    "gravacao_max_segundos",
    "gravacao_silencio_segundos",
    "gravacao_limiar_fala",
    "gravacao_espera_sem_voz",
    "clone_velocidade",
}


def carregar(caminho: Path = ARQUIVO) -> dict[str, int | float | str]:
    dados: dict[str, int | float | str] = dict(PADROES)
    if not caminho.exists():
        return dados
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        texto = linha.split("#", 1)[0].strip()
        if ":" not in texto:
            continue
        chave, valor = texto.split(":", 1)
        chave = chave.strip()
        valor = valor.strip()
        if chave in {"entrada", "saida"}:
            dados[chave] = int(valor)
        elif chave in _CHAVES_FLOAT:
            dados[chave] = float(valor)
        elif chave in _CHAVES_BOOL:
            dados[chave] = valor.lower() in {"1", "true", "sim", "yes"}
        elif chave == "limite_fala_rapida":
            dados[chave] = int(valor)
        else:
            dados[chave] = valor
    return dados


_ORDEM_SALVAR = (
    "entrada",
    "entrada_nome",
    "saida",
    "saida_nome",
    "voz",
    "velocidade",
    "motor",
    "fala_rapida",
    "limite_fala_rapida",
    "whisper_model",
    "whisper_dispositivo",
    "som_pensando",
    "volume_som_pensando",
    "modo_gravacao",
    "segundos_gravacao",
    "gravacao_max_segundos",
    "gravacao_silencio_segundos",
    "gravacao_limiar_fala",
    "gravacao_espera_sem_voz",
    "amostra_voz",
    "clone_idioma",
    "clone_dispositivo",
    "clone_velocidade",
)


def salvar(dados: dict[str, int | float | str | bool], caminho: Path = ARQUIVO) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    linhas: list[str] = []
    vistos: set[str] = set()
    for chave in _ORDEM_SALVAR:
        if chave not in dados:
            continue
        vistos.add(chave)
        linhas.append(_linha_yaml(chave, dados[chave]))
    for chave, valor in dados.items():
        if chave in vistos:
            continue
        linhas.append(_linha_yaml(chave, valor))
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def _linha_yaml(chave: str, valor: int | float | str | bool) -> str:
    if isinstance(valor, bool):
        return f"{chave}: {str(valor).lower()}"
    return f"{chave}: {valor}"


def gravar_parcial(
    caminho: Path,
    *,
    entrada: int | None = None,
    saida: int | None = None,
    entrada_nome: str | None = None,
    saida_nome: str | None = None,
    limpar_entrada_nome: bool = False,
    limpar_saida_nome: bool = False,
    voz: str | None = None,
    velocidade: float | None = None,
    motor: str | None = None,
) -> None:
    atual = carregar(caminho)
    if entrada is not None:
        atual["entrada"] = entrada
    if saida is not None:
        atual["saida"] = saida
    if limpar_entrada_nome:
        atual.pop("entrada_nome", None)
    elif entrada_nome is not None:
        atual["entrada_nome"] = entrada_nome
    if limpar_saida_nome:
        atual.pop("saida_nome", None)
    elif saida_nome is not None:
        atual["saida_nome"] = saida_nome
    if voz is not None:
        atual["voz"] = voz
    if velocidade is not None:
        atual["velocidade"] = velocidade
    if motor is not None:
        atual["motor"] = motor
    salvar(atual, caminho)
