from decimal import Decimal

import pytest

from rh.excecoes import FaixaSalarialInvalida
from rh.organizacao.cargo import Cargo


@pytest.fixture
def analista():
    return Cargo(" Analista de dados ", Decimal("3000"), Decimal("5000"))


def test_cria_o_cargo(analista):
    assert analista.nome == "Analista de dados"
    assert analista.salario_minimo == Decimal("3000")
    assert analista.salario_maximo == Decimal("5000")


@pytest.mark.parametrize("valor, aceita", [
    ("2999.99", False), ("3000", True), ("4000", True), ("5000", True),
    ("5000.01", False),
])
def test_aceita_salario(analista, valor, aceita):
    assert analista.aceita_salario(Decimal(valor)) is aceita


@pytest.mark.parametrize("minimo, maximo", [
    ("5000", "3000"), ("0", "3000"), ("-100", "3000"),
])
def test_faixa_invalida_impede_a_criacao(minimo, maximo):
    with pytest.raises(FaixaSalarialInvalida):
        Cargo("Analista", Decimal(minimo), Decimal(maximo))


def test_definir_faixa(analista):
    analista.definir_faixa(Decimal("3500"), Decimal("6000"))
    assert analista.aceita_salario(Decimal("5500"))
    assert not analista.aceita_salario(Decimal("3200"))


def test_faixa_invalida_nao_muda_a_faixa_atual(analista):
    with pytest.raises(FaixaSalarialInvalida):
        analista.definir_faixa(Decimal("8000"), Decimal("6000"))
    assert analista.salario_minimo == Decimal("3000")


def test_faixa_so_muda_por_definir_faixa(analista):
    with pytest.raises(AttributeError):
        analista.salario_minimo = Decimal("1")


def test_str(analista):
    assert str(analista) == "Analista de dados (R$ 3.000,00 a R$ 5.000,00)"


def test_conferir_faixa_nao_precisa_de_cargo():
    assert Cargo.conferir_faixa("1000", "2000") == (Decimal("1000"),
                                                    Decimal("2000"))
    with pytest.raises(FaixaSalarialInvalida):
        Cargo.conferir_faixa(Decimal("3000"), Decimal("2000"))
