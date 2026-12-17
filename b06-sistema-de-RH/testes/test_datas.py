from datetime import date

import pytest

from rh.datas import somar_anos


@pytest.mark.parametrize("dia, anos, esperado", [
    (date(2024, 3, 10), 1, date(2025, 3, 10)),
    (date(2024, 3, 10), -2, date(2022, 3, 10)),
    (date(2024, 2, 29), 1, date(2025, 2, 28)),
    (date(2024, 2, 29), 4, date(2028, 2, 29)),
])
def test_somar_anos(dia, anos, esperado):
    assert somar_anos(dia, anos) == esperado
