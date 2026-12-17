from decimal import Decimal

import pytest

from rh.dinheiro import centavos


@pytest.mark.parametrize("valor, esperado", [
    ("121.575", "121.58"),    # o meio sobe
    ("2.345", "2.35"),
    ("2.344", "2.34"),
    ("10", "10.00"),
    ("0.005", "0.01"),
])
def test_centavos(valor, esperado):
    assert centavos(Decimal(valor)) == Decimal(esperado)


def test_meio_par_seria_diferente():
    # Sem ROUND_HALF_UP, o Decimal arredondaria 2,345 para 2,34.
    assert round(Decimal("2.345"), 2) == Decimal("2.34")
