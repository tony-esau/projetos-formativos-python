"""Uma vaga aberta e pessoas para concorrer."""

from datetime import date
from decimal import Decimal

import pytest

from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.candidato import Candidato
from rh.recrutamento.vaga import Vaga

DIA = date(2026, 12, 1)


@pytest.fixture
def cargo():
    return Cargo("Desenvolvedor", Decimal("4000"), Decimal("9000"))


@pytest.fixture
def setor():
    return Setor("TI")


@pytest.fixture
def vaga(cargo, setor):
    vaga = Vaga(1, cargo, setor, "Cuidar das APIs", False, DIA, 4)
    vaga.abrir(DIA)
    return vaga


@pytest.fixture
def joao():
    return Candidato("João Alves", "418.273.650-80", "joao@email.com",
                     cadastrado_em=DIA)


@pytest.fixture
def marina():
    return Candidato("Marina Costa", "305.918.264-70",
                     telefone="(88) 99876-5432")
