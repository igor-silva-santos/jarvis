"""Loop de voz com porteiro: espera Jarvis ou Ultron e encaminha ao cérebro."""

from __future__ import annotations

from voice.config_audio import carregar as carregar_audio
from voice.porteiro import Porteiro


def gravar_uma_vez(*, espera_sem_voz: float | None = None):
    from voice import escutar

    if espera_sem_voz is None:
        return escutar.ouvir.gravar_automatico()
    return escutar.ouvir.gravar_automatico(espera_sem_voz=espera_sem_voz)


def texto_ajuda_gravacao() -> str:
    cfg = carregar_audio()
    modo = str(cfg.get("modo_gravacao", "silencio")).lower()
    if modo == "fixo":
        seg = float(cfg.get("segundos_gravacao", 12))
        return f"Cada fala pode durar até {seg:.0f} s."
    sil = float(cfg.get("gravacao_silencio_segundos", 1.8))
    maximo = float(cfg.get("gravacao_max_segundos", 28))
    return (
        f"Paro {sil:.1f} s depois que você calar (máx. {maximo:.0f} s por fala)."
    )


def _aquecer_cerebros(cerebros) -> None:
    """Pergunta mínima para o primeiro pedido real não pagar a carga do modelo."""
    for cerebro in ("jarvis", "ultron"):
        nome = cerebros.nome_falado(cerebro)
        try:
            if cerebros.aquecer_chat(cerebro):
                print(f"{nome}: chat aquecido.")
            else:
                print(f"{nome}: chat não aqueceu agora; o primeiro pedido pode demorar.")
        except Exception as erro:
            print(f"{nome}: chat não aqueceu ({erro}).")


def _avisar_saude(cerebros) -> None:
    """Reconsulta GET /health; o aviso do start não bloqueia o pedido."""
    jarvis_ok = cerebros.no_ar("jarvis")
    ultron_ok = cerebros.no_ar("ultron")
    print(
        "OpenJarvis: no ar."
        if jarvis_ok
        else f"OpenJarvis: fora do ar ({cerebros.url_saude('jarvis')})."
    )
    print(
        "OpenUltron: no ar."
        if ultron_ok
        else f"OpenUltron: fora do ar ({cerebros.url_saude('ultron')})."
    )


def executar_loop() -> None:
    from voice import atender, cerebros, escutar
    from voice.dispositivos import indice_entrada
    from voice.melhor_microfone import usar_melhor

    historico: list[dict[str, str]] = []
    porteiro = Porteiro()
    print("JARVIS/ULTRON — fale Jarvis ou Ultron para ativar. Ctrl+C encerra.")
    entrada = usar_melhor() or indice_entrada()
    print(f"Microfone: {escutar.nome_entrada(entrada)}")
    print(texto_ajuda_gravacao())
    print(f"Legendas em: {escutar.arquivo_legenda()}")
    _avisar_saude(cerebros)
    print("Aquecendo a escuta e a voz. Depois a fala acompanha a legenda.")
    escutar.ouvir.aquecer()
    escutar.falar.aquecer_voz()
    _aquecer_cerebros(cerebros)
    _avisar_saude(cerebros)
    while True:
        try:
            if porteiro.ativo():
                print("\nPode falar o pedido...")
                audio = gravar_uma_vez(espera_sem_voz=porteiro.janela_s)
                if len(audio) == 0:
                    porteiro.fechar()
                    print("(janela encerrada — fale Jarvis ou Ultron de novo)")
                    continue
            else:
                print("\nAguardando o nome Jarvis ou Ultron...")
                audio = gravar_uma_vez()
                if len(audio) == 0:
                    continue
            historico = atender.atender_captura(audio, historico, porteiro)
        except (KeyboardInterrupt, EOFError):
            print("\nAté logo.")
            return
