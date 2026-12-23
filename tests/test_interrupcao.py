"""Interrupção da fala só por tecla, sem cortar o alto-falante."""

from voice import interrupcao


def test_tecla_esc_pede_parar(monkeypatch) -> None:
    monkeypatch.setattr(interrupcao.sys, "platform", "win32")

    class Teclado:
        @staticmethod
        def kbhit():
            return True

        @staticmethod
        def getwch():
            return "\x1b"

    monkeypatch.setitem(__import__("sys").modules, "msvcrt", Teclado)
    assert interrupcao.tecla_interrupcao() == "parar"


def test_sem_tecla_nao_interrompe(monkeypatch) -> None:
    monkeypatch.setattr(interrupcao.sys, "platform", "win32")

    class Teclado:
        @staticmethod
        def kbhit():
            return False

        @staticmethod
        def getwch():
            return ""

    monkeypatch.setitem(__import__("sys").modules, "msvcrt", Teclado)
    assert interrupcao.tecla_interrupcao() is None


def test_motivo_ignora_microfone(monkeypatch) -> None:
    monkeypatch.setattr(interrupcao, "tecla_interrupcao", lambda: None)
    assert interrupcao.motivo_interrupcao(inicio=10.0, agora=12.0) is None


def test_enter_pede_para_ouvir(monkeypatch) -> None:
    monkeypatch.setattr(interrupcao.sys, "platform", "win32")

    class Teclado:
        @staticmethod
        def kbhit():
            return True

        @staticmethod
        def getwch():
            return "\r"

    monkeypatch.setitem(__import__("sys").modules, "msvcrt", Teclado)
    assert interrupcao.tecla_interrupcao() == "ouvir"


def test_descartar_teclas_esvazia_o_buffer(monkeypatch) -> None:
    monkeypatch.setattr(interrupcao.sys, "platform", "win32")
    restantes = ["\r", " "]

    class Teclado:
        @staticmethod
        def kbhit():
            return bool(restantes)

        @staticmethod
        def getwch():
            return restantes.pop(0)

    monkeypatch.setitem(__import__("sys").modules, "msvcrt", Teclado)
    interrupcao.descartar_teclas()
    assert restantes == []
