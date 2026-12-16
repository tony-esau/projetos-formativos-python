from decimal import Decimal

import pytest

from rh.formatacao import formatar_cpf, formatar_moeda


def test_formatar_cpf():
    assert formatar_cpf("52998224725") == "529.982.247-25"


@pytest.mark.parametrize("valor, esperado", [
    ("0", "R$ 0,00"), ("12.5", "R$ 12,50"), ("1234.56", "R$ 1.234,56"),
    ("1000000", "R$ 1.000.000,00"),
])
def test_formatar_moeda(valor, esperado):
    assert formatar_moeda(Decimal(valor)) == esperado