"""Testes do som de espera: configuração e controle da thread (sem tocar áudio)."""

import threading

from voice import som_pensando


def test_ativo_aceita_texto_e_booleano(monkeypatch) -> None:
    for valor, esperado in [
        (True, True),
        ("sim", True),
        ("TRUE", True),
        ("não", False),
        (False, False),
    ]:
        monkeypatch.setattr(som_pensando, "carregar", lambda v=valor: {"som_pensando": v})
        assert som_pensando._ativo() is esperado


def test_ativo_liga_por_padrao(monkeypatch) -> None:
    monkeypatch.setattr(som_pensando, "carregar", lambda: {})
    assert som_pensando._ativo() is True


def test_volume_aceita_numero_texto_e_lixo(monkeypatch) -> None:
    for valor, esperado in [(0.5, 0.5), ("0.2", 0.2), ("abc", 0.07), (None, 0.07)]:
        monkeypatch.setattr(som_pensando, "carregar", lambda v=valor: {"volume_som_pensando": v})
        assert som_pensando._volume() == esperado


def test_iniciar_nao_cria_thread_quando_desligado(monkeypatch) -> None:
    monkeypatch.setattr(som_pensando, "_ativo", lambda: False)
    monkeypatch.setattr(som_pensando, "_thread", None)
    som_pensando.iniciar()
    assert som_pensando._thread is None


def test_iniciar_cria_uma_thread_e_parar_encerra(monkeypatch) -> None:
    monkeypatch.setattr(som_pensando, "_ativo", lambda: True)
    monkeypatch.setattr(som_pensando, "_thread", None)
    vivo = threading.Event()

    def falso_loop() -> None:
        vivo.set()
        som_pensando._parar.wait(2)

    monkeypatch.setattr(som_pensando, "_loop", falso_loop)
    som_pensando.iniciar()
    assert vivo.wait(1)
    primeira = som_pensando._thread
    assert primeira is not None and primeira.is_alive()

    som_pensando.iniciar()
    assert som_pensando._thread is primeira

    som_pensando.parar()
    assert not primeira.is_alive()


def test_parar_sem_thread_nao_explode(monkeypatch) -> None:
    monkeypatch.setattr(som_pensando, "_thread", None)
    som_pensando.parar()
    assert som_pensando._parar.is_set()
