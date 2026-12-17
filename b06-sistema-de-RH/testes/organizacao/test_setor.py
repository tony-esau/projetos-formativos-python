import pytest

from rh.excecoes import FuncionarioNaoEncontrado
from rh.organizacao.setor import Setor


class FuncionarioFalso:
    """Substituto simples do Funcionario, que ainda não existe.

    O Setor só guarda e compara os objetos, então qualquer objeto serve.
    """

    def __init__(self, nome):
        self.nome = nome

    def __str__(self):
        return self.nome


@pytest.fixture
def financeiro():
    return Setor(" Financeiro ")


@pytest.fixture
def ana():
    return FuncionarioFalso("Ana")


@pytest.fixture
def bia():
    return FuncionarioFalso("Bia")


def test_setor_comeca_vazio_e_sem_gestor(financeiro):
    assert financeiro.nome == "Financeiro"
    assert financeiro.gestor is None
    assert len(financeiro) == 0


def test_adicionar_e_contar(financeiro, ana, bia):
    financeiro.adicionar(ana)
    financeiro.adicionar(bia)
    assert len(financeiro) == 2
    assert ana in financeiro


def test_adicionar_duas_vezes_nao_duplica(financeiro, ana):
    financeiro.adicionar(ana)
    financeiro.adicionar(ana)
    assert len(financeiro) == 1


def test_remover(financeiro, ana, bia):
    financeiro.adicionar(ana)
    financeiro.adicionar(bia)
    financeiro.remover(ana)
    assert ana not in financeiro
    assert financeiro.funcionarios() == [bia]


def test_remover_quem_nao_esta(financeiro, ana):
    with pytest.raises(FuncionarioNaoEncontrado):
        financeiro.remover(ana)


def test_funcionarios_devolve_uma_copia(financeiro, ana, bia):
    financeiro.adicionar(ana)
    lista = financeiro.funcionarios()
    lista.append(bia)
    assert len(financeiro) == 1


def test_str(financeiro, ana):
    financeiro.adicionar(ana)
    assert str(financeiro) == "Financeiro (1 funcionário(s))"
