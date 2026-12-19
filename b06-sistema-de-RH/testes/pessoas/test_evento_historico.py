import dataclasses
from datetime import date, datetime, timedelta, timezone

import pytest

from rh.pessoas.evento_historico import EventoHistorico, TipoEvento


@pytest.fixture
def evento():
    return EventoHistorico(date(2026, 11, 5), TipoEvento.ADMISSAO,
                           "Admissão no setor Financeiro")


def test_guarda_os_dados(evento):
    assert evento.data == date(2026, 11, 5)
    assert evento.tipo is TipoEvento.ADMISSAO


def test_evento_nao_pode_ser_alterado(evento):
    with pytest.raises(dataclasses.FrozenInstanceError):
        evento.descricao = "outra coisa"


def test_eventos_iguais_sao_iguais(evento):
    copia = EventoHistorico(date(2026, 11, 5), TipoEvento.ADMISSAO,
                            "Admissão no setor Financeiro",
                            evento.registrado_em)
    assert copia == evento


def test_guarda_o_momento_do_registro():
    antes = datetime.now().astimezone().replace(microsecond=0)
    evento = EventoHistorico(date(2020, 1, 2), TipoEvento.REAJUSTE, "x")
    depois = datetime.now().astimezone()
    # A data do fato é antiga, mas o registro é de agora.
    assert antes <= evento.registrado_em <= depois
    assert evento.registrado_em.tzinfo is not None
    assert evento.registrado_em.microsecond == 0


def test_cada_evento_tem_o_seu_momento():
    # Com default_factory, agora() roda a cada evento criado.
    primeiro = EventoHistorico(date(2026, 1, 1), TipoEvento.REAJUSTE, "a")
    segundo = EventoHistorico(date(2026, 1, 1), TipoEvento.REAJUSTE, "a",
                              primeiro.registrado_em + timedelta(hours=1))
    assert primeiro != segundo


def test_momento_do_registro_em_texto():
    fuso = timezone(timedelta(hours=-3))
    evento = EventoHistorico(date(2026, 12, 16), TipoEvento.REAJUSTE, "x",
                             datetime(2026, 12, 16, 15, 51, 7,
                                      tzinfo=fuso))
    assert evento.momento_do_registro() == "16/12/2026 às 15:51:07"


def test_horario_desconhecido():
    evento = EventoHistorico(date(2026, 1, 1), TipoEvento.REAJUSTE, "x",
                             None)
    assert evento.momento_do_registro() == "horário desconhecido"


def test_str(evento):
    assert str(evento) == ("Admissão em 05/11/2026: "
                           "Admissão no setor Financeiro")


def test_tipo_tem_o_texto_para_mostrar():
    assert TipoEvento.MUDANCA_DE_CARGO.value == "Mudança de cargo"
