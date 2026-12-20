import dataclasses
from datetime import date

import pytest

from rh.excecoes import AfastamentoInvalido
from rh.ponto.afastamento import Afastamento, TipoAfastamento
from rh.ponto.atestado import Atestado
from rh.solicitacao import StatusSolicitacao

DIA = date(2026, 12, 7)


@pytest.fixture
def afastamento():
    return Afastamento(TipoAfastamento.DOENCA, DIA, date(2026, 12, 9))


def test_dias_e_texto(afastamento):
    assert afastamento.dias() == 3
    assert str(afastamento) == "Doença, de 07/12/2026 a 09/12/2026 (3 dia(s))"


def test_inclui(afastamento):
    assert afastamento.inclui(DIA)
    assert afastamento.inclui(date(2026, 12, 9))
    assert not afastamento.inclui(date(2026, 12, 10))


@pytest.mark.parametrize("inicio, fim, cruza", [
    (date(2026, 12, 1), date(2026, 12, 7), True),
    (date(2026, 12, 9), date(2026, 12, 20), True),
    (date(2026, 12, 1), date(2026, 12, 6), False),
    (date(2026, 12, 10), date(2026, 12, 20), False),
])
def test_sobrepoe(afastamento, inicio, fim, cruza):
    assert afastamento.sobrepoe(inicio, fim) is cruza


def test_post_init_valida_as_datas():
    with pytest.raises(AfastamentoInvalido):
        Afastamento(TipoAfastamento.OUTRO, DIA, date(2026, 12, 6))


def test_afastamento_e_imutavel(afastamento):
    with pytest.raises(dataclasses.FrozenInstanceError):
        afastamento.fim = date(2027, 1, 1)


def test_atestado_herda_o_ciclo_de_status():
    atestado = Atestado(DIA, 2, "atestado.pdf", date(2026, 12, 8))
    assert atestado.status is StatusSolicitacao.PENDENTE
    assert atestado.fim() == date(2026, 12, 8)
    assert str(atestado) == ("07/12/2026 a 08/12/2026 (2 dia(s), "
                             "pendente)")
    atestado.aprovar(por=2)
    assert atestado.status is StatusSolicitacao.APROVADA
