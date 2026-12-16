"""Testes do loop de escuta, com entrada e voz falsas."""

import builtins

from voice import escutar


def test_loop_sai_com_sair(monkeypatch, capsys) -> None:
    from voice import melhor_microfone

    monkeypatch.setattr(melhor_microfone, "usar_melhor", lambda: 3)
    monkeypatch.setattr(escutar, "nome_entrada", lambda indice: "Mic")
    monkeypatch.setattr(escutar, "_texto_ajuda_gravacao", lambda: "Ajuda.")
    monkeypatch.setattr(escutar, "arquivo_legenda", lambda: "legenda.txt")
    monkeypatch.setattr(escutar.conversa, "aquecer_modelo", lambda: (True, "qwen3.5:4b"))
    monkeypatch.setattr(escutar.falar, "aquecer_voz", lambda: None)
    monkeypatch.setattr(builtins, "input", lambda prompt: "sair")
    escutar.loop_apertar_para_falar()
    saida = capsys.readouterr().out
    assert "JARVIS" in saida
    assert "Modelo local pronto: qwen3.5:4b" in saida


def test_loop_sai_com_ctrl_c(monkeypatch) -> None:
    from voice import melhor_microfone

    monkeypatch.setattr(melhor_microfone, "usar_melhor", lambda: None)
    monkeypatch.setattr(escutar, "nome_entrada", lambda indice: "Mic")
    monkeypatch.setattr(escutar, "_texto_ajuda_gravacao", lambda: "Ajuda.")
    monkeypatch.setattr(escutar, "arquivo_legenda", lambda: "legenda.txt")
    monkeypatch.setattr(escutar.conversa, "aquecer_modelo", lambda: (False, "x"))
    monkeypatch.setattr(escutar.falar, "aquecer_voz", lambda: None)

    def interrompe(prompt):
        raise KeyboardInterrupt

    monkeypatch.setattr(builtins, "input", interrompe)
    escutar.loop_apertar_para_falar()


def test_main_chama_o_loop(monkeypatch) -> None:
    chamadas = []
    monkeypatch.setattr(escutar, "loop_apertar_para_falar", lambda: chamadas.append(1))
    assert escutar.main() == 0
    assert chamadas == [1]
