from datetime import date, timedelta
from decimal import Decimal

import pytest

from rh.formatacao import (formatar_cpf, formatar_data, formatar_decimal,
                           formatar_dia, formatar_horas, formatar_moeda,
                           formatar_percentual)


def test_formatar_cpf():
    assert formatar_cpf("52998224725") == "529.982.247-25"


@pytest.mark.parametrize("valor, esperado", [
    ("0", "R$ 0,00"), ("12.5", "R$ 12,50"), ("1234.56", "R$ 1.234,56"),
    ("1000000", "R$ 1.000.000,00"),
])
def test_formatar_moeda(valor, esperado):
    assert formatar_moeda(Decimal(valor)) == esperado


@pytest.mark.parametrize("duracao, sinal, texto", [
    (timedelta(hours=3, minutes=20), False, "3h20"),
    (timedelta(hours=3, minutes=20), True, "+3h20"),
    (timedelta(minutes=-45), True, "-0h45"),
    (timedelta(), True, "+0h00"),
    (timedelta(hours=26, minutes=5), False, "26h05"),
])
def test_formatar_horas(duracao, sinal, texto):
    assert formatar_horas(duracao, sinal) == texto


def test_formatar_dia():
    assert formatar_dia(date(2026, 12, 15)) == "ter 15/12"
    assert formatar_dia(date(2026, 12, 19), com_ano=True) == \
        "sáb 19/12/2026"


@pytest.mark.parametrize("valor, casas, esperado", [
    (Decimal("12.345"), 1, "12,3%"), (Decimal("100"), 1, "100,0%"),
    (Decimal("-8.16"), 2, "-8,16%"),
])
def test_formatar_percentual(valor, casas, esperado):
    assert formatar_percentual(valor, casas) == esperado


def test_formatar_decimal_e_data():
    assert formatar_decimal(Decimal("0.333")) == "0,33"
    assert formatar_data(date(2027, 1, 8)) == "08/01/2027"
