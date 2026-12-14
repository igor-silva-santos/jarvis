"""Lista microfones e alto-falantes e guarda os índices escolhidos."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from voice.config_audio import ARQUIVO, carregar, gravar_parcial


def escolher(dispositivos: list, padrao: tuple[int, int]) -> tuple[int, int]:
    entrada = _com_canal(dispositivos, padrao[0], "max_input_channels")
    saida = _com_canal(dispositivos, padrao[1], "max_output_channels")
    if entrada is None or saida is None:
        raise RuntimeError("Microfone ou alto-falante não encontrado.")
    return entrada, saida


def descrever(dispositivos: list) -> str:
    linhas = []
    for indice, item in enumerate(dispositivos):
        nome = item["name"]
        linhas.append(
            f"{indice}: {nome} "
            f"entrada={item['max_input_channels']} saida={item['max_output_channels']}"
        )
    return "\n".join(linhas)


def _marcador(indice: int, ativo: int | None) -> str:
    return " *" if ativo is not None and indice == ativo else ""


def listar_entradas(dispositivos: list, ativo: int | None = None) -> str:
    linhas = []
    for indice, item in enumerate(dispositivos):
        if int(item["max_input_channels"]) <= 0:
            continue
        linhas.append(f"{indice}: {item['name']}{_marcador(indice, ativo)}")
    if not linhas:
        return "(nenhum microfone encontrado)"
    if ativo is not None:
        linhas.append(f"\n(* = microfone em uso no config/audio.yaml: {ativo})")
    return "\n".join(linhas)


def listar_saidas(dispositivos: list, ativo: int | None = None) -> str:
    linhas = []
    for indice, item in enumerate(dispositivos):
        if int(item["max_output_channels"]) <= 0:
            continue
        linhas.append(f"{indice}: {item['name']}{_marcador(indice, ativo)}")
    if not linhas:
        return "(nenhum alto-falante encontrado)"
    if ativo is not None:
        linhas.append(f"\n(* = saída em uso no config/audio.yaml: {ativo})")
    return "\n".join(linhas)


def buscar_indice(dispositivos: list, texto: str, *, saida: bool = False) -> int | None:
    campo = "max_output_channels" if saida else "max_input_channels"
    alvo = texto.lower().strip()
    if not alvo:
        return None
    for indice, item in enumerate(dispositivos):
        if int(item[campo]) <= 0:
            continue
        if alvo in str(item["name"]).lower():
            return indice
    return None


def gravar(caminho: Path, entrada: int, saida: int) -> None:
    gravar_parcial(caminho, entrada=entrada, saida=saida)


def ler(caminho: Path = ARQUIVO) -> tuple[int, int] | None:
    dados = carregar(caminho)
    if "entrada" not in dados or "saida" not in dados:
        return None
    return int(dados["entrada"]), int(dados["saida"])


def _indice_valido(dispositivos: list, indice: int, campo: str) -> bool:
    if indice < 0 or indice >= len(dispositivos):
        return False
    return int(dispositivos[indice][campo]) > 0


def _confere_nome(dispositivos: list, indice: int, nome: str) -> bool:
    if not nome:
        return True
    return nome.lower() in str(dispositivos[indice]["name"]).lower()


def resolver_entrada(dispositivos: list, caminho: Path = ARQUIVO) -> int | None:
    dados = carregar(caminho)
    nome = str(dados.get("entrada_nome", "")).strip()
    if "entrada" in dados:
        indice = int(dados["entrada"])
        if _indice_valido(dispositivos, indice, "max_input_channels") and _confere_nome(
            dispositivos, indice, nome
        ):
            return indice
    if nome:
        achado = buscar_indice(dispositivos, nome, saida=False)
        if achado is not None:
            return achado
    return None


def resolver_saida(dispositivos: list, caminho: Path = ARQUIVO) -> int | None:
    dados = carregar(caminho)
    if "saida" in dados:
        indice = int(dados["saida"])
        if _indice_valido(dispositivos, indice, "max_output_channels"):
            return indice
    nome = str(dados.get("saida_nome", "")).strip()
    if nome:
        achado = buscar_indice(dispositivos, nome, saida=True)
        if achado is not None:
            return achado
    return None


def indice_entrada(caminho: Path = ARQUIVO) -> int | None:
    import sounddevice as sd

    dispositivos = list(sd.query_devices())
    return resolver_entrada(dispositivos, caminho)


def indice_saida(caminho: Path = ARQUIVO) -> int | None:
    import sounddevice as sd

    dispositivos = list(sd.query_devices())
    return resolver_saida(dispositivos, caminho)


def nome_entrada(entrada: int | None) -> str:
    if entrada is None:
        return "(padrão do Windows)"
    import sounddevice as sd

    try:
        return str(sd.query_devices(entrada)["name"])
    except Exception:
        return "(desconhecido)"


def nome_saida(saida: int | None) -> str:
    return nome_entrada(saida)


def _com_canal(dispositivos: list, indice: int, campo: str) -> int | None:
    if 0 <= indice < len(dispositivos) and int(dispositivos[indice][campo]) > 0:
        return indice
    for posicao, item in enumerate(dispositivos):
        if int(item[campo]) > 0:
            return posicao
    return None


def definir_entrada(indice: int, *, nome_busca: str | None = None) -> None:
    dados = carregar()
    extras: dict[str, int | str] = {"entrada": indice}
    if "saida" in dados:
        extras["saida"] = int(dados["saida"])
    if nome_busca:
        extras["entrada_nome"] = nome_busca
    gravar_parcial(ARQUIVO, **extras)
    print(f"Entrada salva: {indice} — {nome_entrada(indice)}")


def definir_saida(indice: int, *, nome_busca: str | None = None) -> None:
    dados = carregar()
    extras: dict[str, int | str] = {"saida": indice}
    if "entrada" in dados:
        extras["entrada"] = int(dados["entrada"])
    if nome_busca:
        extras["saida_nome"] = nome_busca
    gravar_parcial(ARQUIVO, **extras)
    print(f"Saída salva: {indice} — {nome_saida(indice)}")


def definir_por_nome(texto: str, *, saida: bool = False) -> int:
    import sounddevice as sd

    dispositivos = list(sd.query_devices())
    indice = buscar_indice(dispositivos, texto, saida=saida)
    if indice is None:
        raise RuntimeError(f"Nenhum dispositivo contém «{texto}» no nome.")
    if saida:
        definir_saida(indice, nome_busca=texto)
    else:
        definir_entrada(indice, nome_busca=texto)
    return indice


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Áudio do jarvis-casa.")
    parser.add_argument("--list", action="store_true", help="Lista microfones.")
    parser.add_argument("--list-saida", action="store_true", help="Lista alto-falantes.")
    parser.add_argument("--entrada", type=int, help="Grava o índice do microfone.")
    parser.add_argument("--saida", type=int, help="Grava o índice do alto-falante.")
    parser.add_argument(
        "--nome",
        type=str,
        help="Grava microfone cujo nome contém este texto (ex.: USBAudio).",
    )
    parser.add_argument("--nome-saida", type=str, help="Igual --nome, para saída.")
    parser.add_argument("--teste", action="store_true", help="Grava e mostra o nível.")
    parser.add_argument("--atual", action="store_true", help="Mostra o que está no config.")
    return parser.parse_args()


def main() -> int:
    import sounddevice as sd

    args = _argumentos()
    dispositivos = list(sd.query_devices())
    entrada_ativa = resolver_entrada(dispositivos)
    saida_ativa = resolver_saida(dispositivos)
    if args.atual:
        print(f"Microfone: {entrada_ativa} — {nome_entrada(entrada_ativa)}")
        print(f"Saída: {saida_ativa} — {nome_saida(saida_ativa)}")
        return 0
    if args.list:
        print(listar_entradas(dispositivos, entrada_ativa))
        return 0
    if args.list_saida:
        print(listar_saidas(dispositivos, saida_ativa))
        return 0
    if args.nome:
        definir_por_nome(args.nome, saida=False)
        return 0
    if args.nome_saida:
        definir_por_nome(args.nome_saida, saida=True)
        return 0
    if args.entrada is not None:
        definir_entrada(args.entrada)
        return 0
    if args.saida is not None:
        definir_saida(args.saida)
        return 0
    if args.teste:
        from voice.ouvir import diagnosticar, gravar_automatico, transcrever

        audio = gravar_automatico()
        diagnosticar(audio)
        print(transcrever(audio) or "(nada reconhecido)")
        return 0
    entrada, saida = escolher(dispositivos, tuple(sd.default.device))
    gravar(ARQUIVO, entrada, saida)
    print(descrever(dispositivos))
    print(f"Entrada {entrada}, saída {saida}. Salvo em {ARQUIVO}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
