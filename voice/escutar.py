"""Loop de voz: apertar para falar, bom dia e conversa local."""

from __future__ import annotations

import re
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

import numpy as np

from voice import (
    conversa,
    corrigir_transcricao,
    falar,
    frases_jarvis,
    ouvir,
    respostas_rapidas,
    revisar_transcricao,
    som_pensando,
)
from voice.config_audio import carregar as carregar_audio
from voice.config_cerebro import carregar as carregar_cerebro
from voice.dispositivos import nome_entrada
from voice.legenda import arquivo_legenda, mostrar_metricas
from voice.legenda import mostrar as legenda

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT_JARVIS = RAIZ / "scripts" / "jarvis.ps1"
LIMITE_BRIEFING = 180


def pasta_cache() -> Path:
    base = Path.home() / "AppData" / "Local" / "jarvis-casa" / "cache"
    if sys.platform != "win32":
        base = Path.home() / ".local" / "share" / "jarvis-casa" / "cache"
    return base


def pasta_log() -> Path:
    base = Path.home() / "AppData" / "Local" / "jarvis-casa" / "logs"
    if sys.platform != "win32":
        base = Path.home() / ".local" / "share" / "jarvis-casa" / "logs"
    return base


def arquivo_briefing_hoje() -> Path:
    return pasta_cache() / f"briefing-{date.today().isoformat()}.txt"


def normalizar(texto: str) -> str:
    limpo = texto.lower().strip()
    limpo = re.sub(r"[^\w\s]", " ", limpo, flags=re.UNICODE)
    return re.sub(r"\s+", " ", limpo).strip()


def pede_bom_dia(texto_normalizado: str) -> bool:
    compacto = texto_normalizado.replace(" ", "")
    return "bom dia" in texto_normalizado or "bomdia" in compacto


def pede_parar(texto_normalizado: str) -> bool:
    return texto_normalizado in {"para", "cancelar"}


def ler_briefing_cache() -> str | None:
    caminho = arquivo_briefing_hoje()
    if not caminho.is_file():
        return None
    texto = caminho.read_text(encoding="utf-8").strip()
    return texto or None


def salvar_briefing_cache(texto: str) -> None:
    pasta_cache().mkdir(parents=True, exist_ok=True)
    arquivo_briefing_hoje().write_text(texto.strip(), encoding="utf-8")


def registrar_erro(categoria: str, detalhe: str) -> None:
    pasta_log().mkdir(parents=True, exist_ok=True)
    caminho = pasta_log() / "escutar.log"
    linha = f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{categoria}] {detalhe}\n"
    with caminho.open("a", encoding="utf-8") as arquivo:
        arquivo.write(linha)


def gerar_briefing() -> tuple[str | None, str | None]:
    if not SCRIPT_JARVIS.is_file():
        return None, "jarvis.ps1 não encontrado"
    comando = [
        "powershell",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT_JARVIS),
        "digest",
        "--text-only",
        "--fresh",
    ]
    try:
        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=LIMITE_BRIEFING,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return None, "timeout ao gerar briefing"
    if resultado.returncode != 0:
        erro = (resultado.stderr or resultado.stdout or "erro desconhecido").strip()
        return None, erro[:300]
    texto = resultado.stdout.strip()
    if not texto:
        return None, "briefing vazio"
    return texto, None


def tratar_bom_dia() -> None:
    cache = ler_briefing_cache()
    if cache:
        falar.falar(cache, rapido=False)
        return
    _falar_aguarde_curto(frases_jarvis.aviso_preparar_briefing())
    texto, erro = gerar_briefing()
    if texto:
        salvar_briefing_cache(texto)
        falar.falar(texto, rapido=False, mostrar_legenda=False)
        return
    registrar_erro("briefing", erro or "falha")
    falar.falar("Não consegui gerar o briefing agora.", rapido=True)


def _falar_aguarde_curto(frase: str) -> None:
    """Aviso curto sem carregar o Kokoro (libera a CPU para o Ollama)."""
    legenda("JARVIS", frase)
    try:
        import pyttsx3

        motor = pyttsx3.init()
        motor.setProperty("rate", 175)
        motor.say(frase)
        motor.runAndWait()
    except Exception:
        print(frase)


def _falar_com_metricas(
    texto: str,
    *,
    tempo_ouvir: float,
    inicio_total: float,
    tempo_ia: float,
) -> None:
    inicio_voz = time.perf_counter()
    falar.falar(texto, rapido=False, mostrar_legenda=False)
    tempo_voz = time.perf_counter() - inicio_voz
    mostrar_metricas(
        tempo_ia,
        tempo_voz,
        tempo_ouvir,
        time.perf_counter() - inicio_total,
    )


def _usa_respostas_rapidas() -> bool:
    cfg = carregar_cerebro()
    valor = cfg.get("respostas_rapidas", True)
    if isinstance(valor, bool):
        return valor
    return str(valor).lower() in {"1", "true", "sim", "yes"}


def responder_pergunta(
    pergunta: str,
    historico: list[dict[str, str]],
    *,
    tempo_ouvir: float,
    inicio_total: float,
) -> list[dict[str, str]]:
    direta = respostas_rapidas.resposta_direta(pergunta) if _usa_respostas_rapidas() else None
    if direta:
        print("(hora/data direto do relógio — sem Ollama)")
        legenda("JARVIS", direta)
        _falar_com_metricas(
            direta,
            tempo_ouvir=tempo_ouvir,
            inicio_total=inicio_total,
            tempo_ia=0.0,
        )
        return historico

    frase_imediata = frases_jarvis.aviso_antes_ollama()
    print(f"(Ollama) {frase_imediata}")
    _falar_aguarde_curto(frase_imediata)

    pronto = threading.Event()

    def aviso_se_demorar() -> None:
        if not pronto.wait(12.0):
            _falar_aguarde_curto(frases_jarvis.aviso_ollama_demorado())

    thread = threading.Thread(target=aviso_se_demorar, daemon=True)
    thread.start()
    som_pensando.iniciar()
    inicio_ia = time.perf_counter()
    try:
        resposta, diagnostico, modelo, caiu_no_leve = conversa.responder(pergunta, historico)
    finally:
        som_pensando.parar()
    tempo_ia = time.perf_counter() - inicio_ia
    pronto.set()
    thread.join(timeout=0.1)
    if not resposta:
        legenda("JARVIS", diagnostico or "Não consegui responder agora.")
        _falar_com_metricas(
            diagnostico or "Não consegui responder agora.",
            tempo_ouvir=tempo_ouvir,
            inicio_total=inicio_total,
            tempo_ia=tempo_ia,
        )
        return historico
    if caiu_no_leve:
        print(f"(modelo leve {modelo} — menos RAM e CPU)")
        _falar_aguarde_curto("Senhor, usando o modelo mais leve.")
    legenda("JARVIS", resposta)
    _falar_com_metricas(
        resposta,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
        tempo_ia=tempo_ia,
    )
    return conversa.anexar_troca(historico, pergunta, resposta)


def processar_fala(
    texto: str,
    historico: list[dict[str, str]],
    *,
    tempo_ouvir: float,
    inicio_total: float,
) -> list[dict[str, str]]:
    limpo = texto.strip()
    if not limpo:
        return historico
    norm = normalizar(limpo)
    if pede_parar(norm):
        falar.interromper()
        return historico
    if pede_bom_dia(norm):
        tratar_bom_dia()
        return historico
    return responder_pergunta(
        limpo,
        historico,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
    )


def processar_audio(
    audio: np.ndarray,
    historico: list[dict[str, str]],
) -> list[dict[str, str]]:
    inicio_total = time.perf_counter()
    ouvir.diagnosticar(audio)
    inicio_stt = time.perf_counter()
    texto = ouvir.transcrever(audio)
    tempo_ouvir = time.perf_counter() - inicio_stt
    if not texto:
        print("(nada reconhecido)")
        return historico
    original = texto
    texto, nota_correcao = corrigir_transcricao.aplicar(texto)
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
            nota_correcao = nota_correcao or "revisão Ollama"
    legenda("VOCÊ", texto)
    if nota_correcao or texto != original.strip():
        print(f'(Entendido como: "{texto}")')
    return processar_fala(
        texto,
        historico,
        tempo_ouvir=tempo_ouvir,
        inicio_total=inicio_total,
    )


def gravar_uma_vez() -> np.ndarray:
    return ouvir.gravar_automatico()


def _texto_ajuda_gravacao() -> str:
    cfg = carregar_audio()
    modo = str(cfg.get("modo_gravacao", "silencio")).lower()
    if modo == "fixo":
        seg = float(cfg.get("segundos_gravacao", 12))
        return f"Enter: gravar {seg:.0f} s fixos. Fale logo após Enter."
    sil = float(cfg.get("gravacao_silencio_segundos", 1.5))
    maximo = float(cfg.get("gravacao_max_segundos", 28))
    return (
        f"Enter: gravar até você calar ({sil:.1f} s de silêncio, "
        f"máx. {maximo:.0f} s). Fale a frase inteira."
    )


def loop_apertar_para_falar() -> None:
    historico: list[dict[str, str]] = []
    from voice.melhor_microfone import usar_melhor

    print("JARVIS — apertar para falar.")
    print(f"Microfone: {nome_entrada(usar_melhor())}")
    print(_texto_ajuda_gravacao() + " Ctrl+C: sair.")
    print(f"Legendas em: {arquivo_legenda()}")
    ok, nome = conversa.aquecer_modelo()
    print(f"Modelo local pronto: {nome}." if ok else "Não aqueceu; confira o Ollama.")
    print("Aquecendo a voz Kokoro (uma vez; ~20 s). Depois a fala acompanha a legenda.")
    falar.aquecer_voz()
    while True:
        try:
            entrada = input("\n[Enter para falar] ")
        except (KeyboardInterrupt, EOFError):
            print("\nAté logo.")
            return
        if entrada.strip().lower() in {"sair", "exit", "q"}:
            return
        audio = gravar_uma_vez()
        historico = processar_audio(audio, historico)


def main() -> int:
    loop_apertar_para_falar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
