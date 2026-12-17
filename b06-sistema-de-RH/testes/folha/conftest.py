"""Uma empresa pequena para os testes da folha."""

from datetime import date
from decimal import Decimal

import pytest

from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH


@pytest.fixture
def empresa():
    empresa = Empresa("Teste")
    for nome in ("RH", "TI"):
        empresa.adicionar_setor(Setor(nome))
    empresa.adicionar_cargo(Cargo("Analista", Decimal("1500"),
                                  Decimal("12000")))
    return empresa


@pytest.fixture
def carla(empresa):
    """A gerente de RH."""

    carla = GerenteRH(empresa, "Carla Lima", "111.444.777-35", 1,
                      empresa.buscar_cargo("Analista"),
                      empresa.buscar_setor("RH"), Decimal("9500"),
                      date(2020, 1, 6))
    empresa.adicionar_funcionario(carla)
    return carla


@pytest.fixture
def davi(empresa, carla):
    """O analista de RH."""

    davi = AnalistaRH(empresa, "Davi Melo", "390.533.447-05", 2,
                      empresa.buscar_cargo("Analista"),
                      empresa.buscar_setor("RH"), Decimal("4200"),
                      date(2021, 7, 12))
    empresa.adicionar_funcionario(davi)
    return davi


@pytest.fixture
def ana(empresa, davi):
    """Uma funcionária de TI, admitida em 2024."""

    return davi.admitir("Ana Souza", "529.982.247-25",
                        empresa.buscar_cargo("Analista"),
                        empresa.buscar_setor("TI"), Decimal("4000"),
                        date(2024, 3, 10))
