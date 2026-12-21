"""Loop de apertar para falar. Separado para o escutar caber no teto de linhas."""

from __future__ import annotations

from voice.config_audio import carregar as carregar_audio


def gravar_uma_vez():
    from voice import escutar

    return escutar.ouvir.gravar_automatico()


def texto_ajuda_gravacao() -> str:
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


def executar_loop() -> None:
    from voice import escutar
    from voice.melhor_microfone import usar_melhor

    historico: list[dict[str, str]] = []
    print("JARVIS — apertar para falar.")
    print(f"Microfone: {escutar.nome_entrada(usar_melhor())}")
    print(texto_ajuda_gravacao() + " Ctrl+C: sair.")
    print(f"Legendas em: {escutar.arquivo_legenda()}")
    ok, nome = escutar.conversa.aquecer_modelo()
    print(f"Modelo local pronto: {nome}." if ok else "Não aqueceu; confira o Ollama.")
    print("Aquecendo a voz Kokoro (uma vez; ~20 s). Depois a fala acompanha a legenda.")
    escutar.falar.aquecer_voz()
    while True:
        try:
            entrada = input("\n[Enter para falar] ")
        except (KeyboardInterrupt, EOFError):
            print("\nAté logo.")
            return
        if entrada.strip().lower() in {"sair", "exit", "q"}:
            return
        audio = gravar_uma_vez()
        historico = escutar.processar_audio(audio, historico)
