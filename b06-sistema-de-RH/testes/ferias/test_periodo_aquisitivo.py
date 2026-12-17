from datetime import date

import pytest

from rh.excecoes import PeriodoDeFeriasInvalido
from rh.ferias.periodo_aquisitivo import PeriodoAquisitivo
from rh.ferias.solicitacao_ferias import SolicitacaoFerias


@pytest.fixture
def periodo():
    return PeriodoAquisitivo(date(2024, 3, 10))


def pedir(periodo, dias):
    """Liga um pedido de tantos dias ao período, sem outras regras."""

    pedido = SolicitacaoFerias(periodo, date(2027, 1, 4), dias,
                               date(2026, 12, 1))
    periodo._adicionar(pedido)
    return pedido


def test_datas_do_periodo(periodo):
    assert periodo.fim == date(2025, 3, 9)
    assert periodo.limite_para_gozo() == date(2026, 3, 9)
    assert str(periodo) == ("10/03/2024 a 09/03/2025 (30 dias, 30 "
                            "disponíveis)")


@pytest.mark.parametrize("faltas, dias", [
    (0, 30), (5, 30), (6, 24), (14, 24), (15, 18), (23, 18),
    (24, 12), (32, 12), (33, 0),
])
def test_dias_de_direito_pelas_faltas(faltas, dias):
    assert PeriodoAquisitivo.dias_de_direito(faltas) == dias


def test_pendentes_reservam_dias_e_canceladas_devolvem(periodo):
    pedido = pedir(periodo, 20)
    assert periodo.dias_disponiveis() == 10
    pedido.cancelar(hoje=date(2026, 12, 1))
    assert periodo.dias_disponiveis() == 30


def test_vencido(periodo):
    assert not periodo.vencido(date(2026, 3, 9))
    assert periodo.vencido(date(2026, 3, 10))
    pedir(periodo, 30)
    assert not periodo.vencido(date(2026, 3, 10))


@pytest.mark.parametrize("ja_pedidos, dias", [
    ([], 30), ([], 20), ([], 15), ([], 14), ([20], 10), ([20], 5),
    ([14], 11), ([5], 25), ([5], 14), ([5, 5], 20), ([10, 6], 14),
])
def test_divisoes_validas(periodo, ja_pedidos, dias):
    for n in ja_pedidos:
        pedir(periodo, n)
    periodo.conferir_divisao(dias)


@pytest.mark.parametrize("ja_pedidos, dias, trecho", [
    ([], 4, "pelo menos 5"),
    ([], 27, "Sobrariam 3"),
    ([10, 6], 10, "Sobrariam 4"),
    ([5, 5], 15, "Sobrariam 5"),
    ([10, 5, 5], 5, "no máximo 3"),
    ([5, 5], 5, "Sobrariam 15"),
    ([5], 12, "14 dias"),
    ([6], 11, "14 dias"),
])
def test_divisoes_invalidas(periodo, ja_pedidos, dias, trecho):
    for n in ja_pedidos:
        pedir(periodo, n)
    with pytest.raises(PeriodoDeFeriasInvalido, match=trecho):
        periodo.conferir_divisao(dias)
