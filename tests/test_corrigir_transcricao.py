"""Correção de transcrições confusas."""

from voice.corrigir_transcricao import _normalizar, _parece_hora_errada, aplicar


def test_palavra_parecida_com_hora_nao_vira_comando() -> None:
    for entrada in ("cora\u00e7\u00e3o", "ora\u00e7\u00e3o", "cura\u00e7\u00e3o"):
        assert aplicar(entrada) == (entrada, None)


def test_moa_republica_e_procuram() -> None:
    texto, nota = aplicar("Quem procuram a Moa Rep\u00fablica no Brasil?")
    assert "proclamou" in texto.lower()
    assert "moa" not in texto.lower()
    assert nota is not None


def test_frase_normal_nao_muda() -> None:
    texto, nota = aplicar("explique o sistema solar")
    assert texto == "explique o sistema solar"
    assert nota is None


def test_normalizar_tira_acento_e_pontuacao() -> None:
    assert _normalizar("CORA\u00c7\u00c3O!") == "coracao"


def test_texto_vazio_nao_muda() -> None:
    assert aplicar("   ") == ("", None)


def test_comando_semantico_nao_vira_pergunta_de_hora() -> None:
    texto, nota = aplicar("Jarvis, pr\u00f3xima m\u00fasica.")
    assert "hora" not in texto.lower()
    assert "proxima musica" in texto.lower() or "próxima música" in texto.lower()
    assert nota is None or "hora" not in (nota or "")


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
    texto, nota = aplicar("Quem proclamou Rep\u00fablica do Brasil?")
    assert "proclamou a Rep\u00fablica" in texto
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


def test_curacao_com_contexto_nao_vira_que_horas() -> None:
    assert aplicar("curacao de amigos") == ("curacao de amigos", None)


def test_pergunta_sobre_oracao_nao_vira_que_horas() -> None:
    entrada = "que ora\u00e7\u00e3o \u00e9 essa"
    assert aplicar(entrada) == (entrada, None)


def test_que_oracao_vira_que_horas() -> None:
    texto, nota = aplicar("que oração")
    assert texto == "que horas são"
    assert nota == "ouvi como horário"


def test_que_hora_sao_vira_que_horas() -> None:
    texto, nota = aplicar("que hora são")
    assert texto == "que horas são"
    assert nota == "ouvi como horário"


def test_quem_proclamou_rep_publica_sem_acento_recebe_artigo() -> None:
    texto, nota = aplicar("Quem proclamou republica do Brasil?")
    assert texto == "Quem proclamou a republica do Brasil?"
    assert nota is not None


def test_taquacetuba_vira_taquarituba() -> None:
    texto, nota = aplicar("veja o clima de taquacetuba")
    assert "Taquarituba" in texto
    assert nota == "Taquarituba"


def test_pergunta_combinada_de_hora_e_data_nao_vira_so_data() -> None:
    entrada = "que horas são que dia e hoje e ve para mim o clima de taquacetuba"
    texto, _nota = aplicar(entrada)
    assert "hora" in texto.lower()
    assert "clima" in texto.lower()


def test_quem_proclamou_nome_proprio_nao_recebe_artigo() -> None:
    for frase in (
        "Quem proclamou Dom Pedro?",
        "Quem proclamou Napoleão?",
        "Quem proclamou Napoleão Bonaparte?",
    ):
        texto, nota = aplicar(frase)
        assert texto == frase
        assert nota is None
