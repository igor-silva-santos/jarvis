"""Porteiro: o nome Jarvis ou Ultron libera o atendimento."""

from voice.porteiro import (
    Porteiro,
    comando_preservado,
    contem_nome,
    extrair_comando,
    identificar_cerebro,
    so_o_nome,
)


def test_detecta_nome_e_variantes_do_whisper() -> None:
    assert contem_nome("Jarvis")
    assert contem_nome("ei Jervis, que horas são")
    assert contem_nome("Jarves abre o chrome")
    assert not contem_nome("que horas são")
    assert not contem_nome("Ah, caralho!")


def test_detecta_ultron_e_escolhe_o_cerebro() -> None:
    assert identificar_cerebro("Ultron, que horas são") == "ultron"
    assert identificar_cerebro("ei Ultrum") == "ultron"
    assert identificar_cerebro("Jarvis, o clima") == "jarvis"
    assert identificar_cerebro("Jarvis e Ultron") == "jarvis"
    assert identificar_cerebro("que horas são") == ""


def test_so_o_nome_pede_o_proximo_pedido() -> None:
    assert so_o_nome("Jarvis")
    assert so_o_nome("Oi, Jarvis!")
    assert so_o_nome("Ultron")
    assert not so_o_nome("Jarvis, abre o chrome")
    assert not so_o_nome("Ultron, o clima")


def test_tira_o_nome_e_preserva_o_pedido() -> None:
    assert comando_preservado("Jarvis, abre o chrome") == "abre o chrome"
    assert comando_preservado("que horas são, Jarvis") == "que horas são"
    assert comando_preservado("Ultron, o clima") == "o clima"
    assert "chrome" in extrair_comando("Jarvis abre o chrome")


def test_ignora_fala_sem_o_nome() -> None:
    porteiro = Porteiro()
    decisao = porteiro.decidir("Ah, caralho!")
    assert decisao.acao == "ignorar"
    assert not porteiro.ativo()


def test_ignora_que_oracao_e_que_hora_sao() -> None:
    porteiro = Porteiro()
    assert porteiro.decidir("que oração").acao == "ignorar"
    assert porteiro.decidir("que hora são").acao == "ignorar"
    assert porteiro.decidir("que horas são").acao == "ignorar"
    assert not porteiro.ativo()


def test_nome_com_pedido_atende_na_mesma_fala() -> None:
    porteiro = Porteiro()
    decisao = porteiro.decidir("Jarvis, que horas são")
    assert decisao.acao == "atender"
    assert decisao.comando == "que horas são"
    assert decisao.cerebro == "jarvis"
    assert not porteiro.ativo()


def test_ultron_com_pedido_escolhe_openultron() -> None:
    porteiro = Porteiro()
    decisao = porteiro.decidir("Ultron, que horas são")
    assert decisao.acao == "atender"
    assert decisao.comando == "que horas são"
    assert decisao.cerebro == "ultron"


def test_morreu_ultron_preserva_pesquisa_da_musica() -> None:
    porteiro = Porteiro()
    decisao = porteiro.decidir(
        "Morreu? Ultron, pesquise a música do Alok para mim, no YouTube Music."
    )
    assert decisao.acao == "atender"
    assert decisao.cerebro == "ultron"
    assert "música do Alok" in decisao.comando
    assert "YouTube Music" in decisao.comando
    assert "Ultron" not in decisao.comando


def test_outro_um_acorda_ultron() -> None:
    porteiro = Porteiro()
    decisao = porteiro.decidir("Outro um, que horas são")
    assert decisao.acao == "atender"
    assert decisao.comando == "que horas são"
    assert decisao.cerebro == "ultron"
    assert identificar_cerebro("Outron, o clima") == "ultron"
    assert identificar_cerebro("Outro que oração") == "ultron"


def test_outro_caminho_nao_acorda() -> None:
    porteiro = Porteiro()
    assert identificar_cerebro("outro caminho") == ""
    assert porteiro.decidir("outro caminho").acao == "ignorar"
    assert porteiro.decidir("O Brasil está em português do Brasil.").acao == "ignorar"
    assert porteiro.decidir("pegue o outro copo").acao == "ignorar"


def test_so_jarvis_abre_janela_e_aceita_o_proximo() -> None:
    porteiro = Porteiro(janela_s=10.0)
    acordar = porteiro.decidir("Jarvis", agora=100.0)
    assert acordar.acao == "acordar"
    assert acordar.cerebro == "jarvis"
    assert porteiro.ativo(agora=105.0)
    pedido = porteiro.decidir("abre o chrome", agora=106.0)
    assert pedido.acao == "atender"
    assert pedido.comando == "abre o chrome"
    assert pedido.cerebro == "jarvis"
    assert not porteiro.ativo(agora=106.0)


def test_so_ultron_abre_janela_do_ultron() -> None:
    porteiro = Porteiro(janela_s=10.0)
    acordar = porteiro.decidir("Ultron", agora=10.0)
    assert acordar.acao == "acordar"
    assert acordar.cerebro == "ultron"
    pedido = porteiro.decidir("o clima agora", agora=12.0)
    assert pedido.cerebro == "ultron"
    assert pedido.comando == "o clima agora"


def test_janela_expira_e_volta_a_exigir_o_nome() -> None:
    porteiro = Porteiro(janela_s=10.0)
    porteiro.decidir("Jarvis", agora=50.0)
    assert not porteiro.ativo(agora=61.0)
    decisao = porteiro.decidir("abre o chrome", agora=61.0)
    assert decisao.acao == "ignorar"
