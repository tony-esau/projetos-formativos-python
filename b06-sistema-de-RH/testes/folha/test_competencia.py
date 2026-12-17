from datetime import date

import pytest

from rh.folha.competencia import Competencia


def test_texto_e_chave():
    competencia = Competencia(2026, 3)
    assert str(competencia) == "03/2026"
    assert competencia.chave() == "2026-03"


@pytest.mark.parametrize("texto", ["03/2026", " 3/2026 ", "2026-03"])
def test_de_texto(texto):
    assert Competencia.de_texto(texto) == Competencia(2026, 3)


@pytest.mark.parametrize("texto", ["", "março", "13/2026", "2026"])
def test_texto_invalido(texto):
    with pytest.raises(ValueError):
        Competencia.de_texto(texto)


def test_dias_do_mes():
    assert Competencia(2028, 2).ultimo_dia() == date(2028, 2, 29)
    assert Competencia(2026, 2).ultimo_dia() == date(2026, 2, 28)
    assert Competencia(2026, 12).primeiro_dia() == date(2026, 12, 1)


def test_ordem_pelo_ano_e_depois_pelo_mes():
    assert Competencia(2026, 12) < Competencia(2027, 1)
    assert sorted([Competencia(2027, 1), Competencia(2026, 3)])[0] == \
        Competencia(2026, 3)


def test_de_data():
    assert Competencia.de_data(date(2026, 12, 17)) == Competencia(2026, 12)
