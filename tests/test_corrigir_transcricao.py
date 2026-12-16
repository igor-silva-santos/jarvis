"""Correção de transcrições confusas."""

from voice.corrigir_transcricao import _normalizar, _parece_hora_errada, aplicar


def test_curacao_vira_que_horas() -> None:
    texto, nota = aplicar("curação")
    assert texto == "que horas são"
    assert nota is not None


def test_moa_republica_e_procuram() -> None:
    texto, nota = aplicar("Quem procuram a Moa República no Brasil?")
    assert "proclamou" in texto.lower()
    assert "moa" not in texto.lower()
    assert nota is not None


def test_frase_normal_nao_muda() -> None:
    texto, nota = aplicar("explique o sistema solar")
    assert texto == "explique o sistema solar"
    assert nota is None


def test_normalizar_tira_acento_e_pontuacao() -> None:
    assert _normalizar("CORAÇÃO!") == "coracao"


def test_texto_vazio_nao_muda() -> None:
    assert aplicar("   ") == ("", None)


def test_coracao_vira_que_horas() -> None:
    texto, nota = aplicar("coração")
    assert texto == "que horas são"
    assert nota == "ouvi como horário"


def test_data_errada_vira_que_dia_e_hoje() -> None:
    texto, nota = aplicar("qual dia agora")
    assert texto == "que dia é hoje"
    assert nota == "ouvi como data"


def test_que_dia_correto_nao_e_reescrito() -> None:
    texto, nota = aplicar("que dia é hoje?")
    assert texto == "que dia é hoje?"
    assert nota is None


def test_horario_no_meio_de_frase_longa_nao_e_reescrito() -> None:
    texto = "isso foi um grande curacao de amigos ontem"
    assert len(_normalizar(texto)) > 40
    assert aplicar(texto) == (texto, None)


def test_pergunta_de_data_longa_nao_e_reescrita() -> None:
    texto = "me diga por favor que dia e data isso vai acontecer agora mesmo ok"
    assert len(_normalizar(texto)) > 50
    assert aplicar(texto) == (texto, None)


def test_parece_hora_errada_com_palavra_hora() -> None:
    assert _parece_hora_errada("que horas sao")


def test_quem_proclamou_ganha_o_a() -> None:
    texto, nota = aplicar("Quem proclamou República do Brasil?")
    assert "proclamou a República" in texto
    assert nota is not None


def test_quem_proclamou_com_artigo_nao_muda() -> None:
    for frase in (
        "Quem proclamou o Brasil?",
        "Quem proclamou o decreto?",
        "Quem proclamou a República?",
    ):
        texto, nota = aplicar(frase)
        assert texto == frase
        assert nota is None


def test_curacao_com_contexto_vira_que_horas() -> None:
    texto, nota = aplicar("curacao de amigos")
    assert texto == "que horas são"
    assert nota == "ouvi como horário"


def test_que_oracao_vira_que_horas() -> None:
    texto, nota = aplicar("que oração é essa")
    assert texto == "que horas são"
    assert nota == "ouvi como horário"


def test_que_ora_vira_que_horas() -> None:
    texto, nota = aplicar("que ora são")
    assert texto == "que horas são"
    assert nota == "ouvi como horário"


def test_quem_proclamou_rep_publica_sem_acento_recebe_artigo() -> None:
    texto, nota = aplicar("Quem proclamou republica do Brasil?")
    assert texto == "Quem proclamou a republica do Brasil?"
    assert nota is not None


def test_quem_proclamou_nome_proprio_nao_recebe_artigo() -> None:
    for frase in (
        "Quem proclamou Dom Pedro?",
        "Quem proclamou Napoleão?",
        "Quem proclamou Napoleão Bonaparte?",
    ):
        texto, nota = aplicar(frase)
        assert texto == frase
        assert nota is None
