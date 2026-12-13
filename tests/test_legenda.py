"""Testes das legendas."""

from voice.legenda import mostrar, mostrar_metricas


def test_mostrar_nao_explode_com_texto_vazio(capsys) -> None:
    mostrar("JARVIS", "   ")
    assert capsys.readouterr().out == ""


def test_metricas_aparecem_no_console(capsys) -> None:
    mostrar_metricas(1.2, 3.4, 2.0, 6.6)
    saida = capsys.readouterr().out
    assert "Ouvir: 2.0 s" in saida
    assert "IA: 1.2 s" in saida
    assert "Voz: 3.4 s" in saida
    assert "Total: 6.6 s" in saida
