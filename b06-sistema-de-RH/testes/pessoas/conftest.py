"""Fixtures compartilhadas pelos testes desta pasta.

O pytest lê o conftest.py sozinho: as fixtures daqui ficam disponíveis
em todos os arquivos de teste da pasta, sem import.
"""

from datetime import date
from decimal import Decimal

import pytest

from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH

CPF_GERENTE = "111.444.777-35"
CPF_ANALISTA = "390.533.447-05"
CPF_ANA = "529.982.247-25"


@pytest.fixture
def empresa():
    """Uma empresa com três setores e três cargos, ainda sem ninguém."""

    empresa = Empresa("Padaria Bom Pão")
    for nome in ("Financeiro", "TI", "RH"):
        empresa.adicionar_setor(Setor(nome))
    empresa.adicionar_cargo(
        Cargo("Analista", Decimal("3000"), Decimal("5000")))
    empresa.adicionar_cargo(
        Cargo("Coordenador", Decimal("6000"), Decimal("9000")))
    empresa.adicionar_cargo(
        Cargo("Analista de RH", Decimal("3000"), Decimal("8000")))
    return empresa


@pytest.fixture
def gerente(empresa):
    """O primeiro funcionário: alguém precisa existir para admitir os
    outros, então ele é criado e cadastrado direto.
    """

    gerente = GerenteRH(empresa, "Carla Lima", CPF_GERENTE, 1,
                        empresa.buscar_cargo("Analista de RH"),
                        empresa.buscar_setor("RH"), Decimal("7500"),
                        date(2020, 1, 6))
    empresa.adicionar_funcionario(gerente)
    return gerente


@pytest.fixture
def analista(empresa, gerente):
    """Um analista de RH, cadastrado depois da gerente."""

    analista = AnalistaRH(empresa, "Davi Melo", CPF_ANALISTA, 2,
                          empresa.buscar_cargo("Analista de RH"),
                          empresa.buscar_setor("RH"), Decimal("4000"),
                          date(2022, 5, 2))
    empresa.adicionar_funcionario(analista)
    return analista


@pytest.fixture
def ana(empresa, analista):
    """Uma funcionária comum do Financeiro, admitida pelo analista."""

    return analista.admitir("Ana Souza", CPF_ANA,
                            empresa.buscar_cargo("Analista"),
                            empresa.buscar_setor("Financeiro"),
                            Decimal("4000"), date(2024, 3, 10))
