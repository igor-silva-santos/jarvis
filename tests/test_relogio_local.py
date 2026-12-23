"""Relógio local enviado no pedido HTTP."""

from datetime import datetime

from voice.relogio_local import (
    FUSO,
    ajustar_resposta,
    contexto_sistema,
    pedido_com_relogio,
    texto,
)


def test_texto_traz_data_hora_e_fuso() -> None:
    instante = datetime(2026, 12, 23, 20, 36)
    assert texto(instante) == f"quarta-feira, 23/12/2026, 20:36, fuso {FUSO}"


def test_contexto_pede_para_nao_inventar() -> None:
    frase = contexto_sistema(datetime(2026, 12, 23, 20, 36))
    assert "23/12/2026" in frase
    assert "America/Sao_Paulo" in frase
    assert "Não invente" in frase
    assert "português do Brasil" in frase
    assert "24 horas" in frase


def test_contexto_do_ultron_pede_portugues_e_fala_curta() -> None:
    frase = contexto_sistema(datetime(2026, 12, 23, 20, 36), cerebro="ultron")
    assert "português do Brasil" in frase
    assert "nunca em inglês" in frase
    assert "24 horas" in frase
    assert "faladas em voz alta" in frase


def test_pedido_leva_o_relogio_sem_trocar_a_pergunta() -> None:
    saida = pedido_com_relogio("que horas são", datetime(2026, 12, 23, 20, 36))
    assert "que horas são" in saida
    assert "Pedido completo do usuário:" in saida
    assert "23/12/2026" in saida
    assert "20:36" in saida


def test_pedido_do_ultron_pede_portugues() -> None:
    saida = pedido_com_relogio(
        "que horas são", datetime(2026, 12, 23, 20, 36), cerebro="ultron"
    )
    assert "que horas são" in saida
    assert "português do Brasil" in saida
    assert "24 horas" in saida


def test_hora_em_ingles_vira_portugues_24h() -> None:
    ingles = (
        "The current time in the user's time zone is 10:44 PM on Wednesday, "
        "December 23, 2026, in the America/Sao_Paulo time zone."
    )
    saida = ajustar_resposta(
        "que horas são", ingles, datetime(2026, 12, 23, 20, 44)
    )
    assert saida == "São 20h44 de quarta-feira, 23 de dezembro de 2026."
    assert "PM" not in saida
