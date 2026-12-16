import dataclasses
from datetime import date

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
                            "Admissão no setor Financeiro")
    assert copia == evento


def test_str(evento):
    assert str(evento) == ("05/11/2026 · Admissão · "
                           "Admissão no setor Financeiro")


def test_tipo_tem_o_texto_para_mostrar():
    assert TipoEvento.MUDANCA_DE_CARGO.value == "Mudança de cargo"