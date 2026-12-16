"""Testes do som de espera: configuração e controle da thread (sem tocar áudio)."""

import sys
import threading
import types

import numpy as np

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


def test_loop_escreve_blocos_e_para(monkeypatch) -> None:
    escritos = []
    opcoes = {}

    class Stream:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def write(self, dados):
            escritos.append(dados)
            if len(escritos) == 2:
                som_pensando._parar.set()

    def abrir(**kwargs):
        opcoes.update(kwargs)
        return Stream()

    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(OutputStream=abrir))
    monkeypatch.setattr(som_pensando, "_volume", lambda: 0.5)
    monkeypatch.setattr(som_pensando, "indice_saida", lambda: 7)
    som_pensando._parar.clear()
    som_pensando._loop()

    assert opcoes == {"samplerate": 22050, "channels": 1, "dtype": "float32", "device": 7}
    assert len(escritos) == 2
    assert escritos[0].shape == (int(22050 * 0.06), 1)
    assert escritos[0].dtype == np.float32
    assert float(np.max(np.abs(escritos[0]))) > 0
    assert not np.array_equal(escritos[0], escritos[1])


def test_loop_ignora_erro_do_aparelho(monkeypatch) -> None:
    def abrir(**kwargs):
        raise RuntimeError("sem áudio")

    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(OutputStream=abrir))
    monkeypatch.setattr(som_pensando, "_volume", lambda: 0.5)
    monkeypatch.setattr(som_pensando, "indice_saida", lambda: None)
    som_pensando._parar.clear()
    som_pensando._loop()


def test_parar_sem_thread_nao_explode(monkeypatch) -> None:
    monkeypatch.setattr(som_pensando, "_thread", None)
    som_pensando.parar()
    assert som_pensando._parar.is_set()
