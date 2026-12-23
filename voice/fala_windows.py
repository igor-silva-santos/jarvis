"""Voz do Windows (SAPI). Recria o motor a cada fala para não emudecer."""

from __future__ import annotations

_motor = None


def motor_atual():
    return _motor


def _escolher_voz(motor, quem: str) -> None:
    try:
        vozes = list(motor.getProperty("voices") or [])
    except Exception:
        return
    portugues: list = []
    outras: list = []
    for voz in vozes:
        nome = f"{getattr(voz, 'name', '')} {getattr(voz, 'id', '')}".lower()
        if "brazil" in nome or "portuguese" in nome or "maria" in nome or "pt-br" in nome:
            portugues.append(voz)
        else:
            outras.append(voz)
    candidatas = portugues or outras or vozes
    if not candidatas:
        return
    indice = 1 if quem == "ultron" and len(candidatas) > 1 else 0
    motor.setProperty("voice", candidatas[indice].id)


def _ritmo(quem: str) -> int:
    return 205 if quem == "ultron" else 190


def parar() -> None:
    global _motor
    if _motor is None:
        return
    try:
        _motor.stop()
    except Exception:
        pass
    _motor = None


def aquecer() -> None:
    """Carrega o SAPI sem falar, para a primeira resposta não pagar o init."""
    global _motor
    import pyttsx3

    parar()
    _motor = pyttsx3.init()
    _motor.setProperty("rate", _ritmo("jarvis"))
    _escolher_voz(_motor, "jarvis")


def falar(texto: str, *, quem: str = "jarvis") -> None:
    global _motor
    import pyttsx3

    parar()
    _motor = pyttsx3.init()
    _motor.setProperty("rate", _ritmo(quem))
    _escolher_voz(_motor, quem)
    _motor.say(texto)
    _motor.runAndWait()
