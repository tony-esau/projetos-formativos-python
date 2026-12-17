from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import FuncionarioDesligado
from rh.pessoas.gestor import Gestor

CPF_BRUNO = "987.654.321-00"


@pytest.fixture
def bruno(empresa, analista):
    return analista.admitir("Bruno Reis", CPF_BRUNO,
                            empresa.buscar_cargo("Analista"),
                            empresa.buscar_setor("Financeiro"),
                            Decimal("4200"), date(2023, 8, 1))


def test_a_partir_de_copia_os_dados(ana):
    gestor = Gestor.a_partir_de(ana)
    assert isinstance(gestor, Gestor)
    assert gestor.papel() == "Gestor"
    assert (gestor.nome, gestor.cpf, gestor.matricula) == (
        ana.nome, ana.cpf, ana.matricula)
    assert gestor.salario == ana.salario
    assert gestor.data_admissao == ana.data_admissao


def test_a_partir_de_troca_o_objeto_no_setor(empresa, ana):
    financeiro = empresa.buscar_setor("Financeiro")
    gestor = Gestor.a_partir_de(ana)
    assert gestor in financeiro
    assert ana not in financeiro
    assert len(financeiro) == 1


def test_a_partir_de_mantem_o_historico(ana):
    ana.salario = Decimal("4500")
    gestor = Gestor.a_partir_de(ana)
    assert gestor.historico() == ana.historico()


def test_a_partir_de_desligado(ana):
    ana._desligar(date(2026, 1, 31))
    with pytest.raises(FuncionarioDesligado):
        Gestor.a_partir_de(ana)


def test_sem_setor_gerido_a_equipe_e_vazia(ana):
    assert Gestor.a_partir_de(ana).consultar_equipe() == []


def test_assumir_atualiza_os_dois_lados(empresa, ana, bruno):
    financeiro = empresa.buscar_setor("Financeiro")
    gestor = Gestor.a_partir_de(ana)
    gestor._assumir(financeiro)
    assert gestor.setor_gerido is financeiro
    assert financeiro.gestor is gestor
    assert gestor.consultar_equipe() == [bruno]


def test_assumir_outro_setor_libera_o_anterior(empresa, ana):
    financeiro = empresa.buscar_setor("Financeiro")
    ti = empresa.buscar_setor("TI")
    gestor = Gestor.a_partir_de(ana)
    gestor._assumir(financeiro)
    gestor._assumir(ti)
    assert financeiro.gestor is None
    assert ti.gestor is gestor


def test_desligar_gestor_libera_o_setor(empresa, ana):
    financeiro = empresa.buscar_setor("Financeiro")
    gestor = Gestor.a_partir_de(ana)
    gestor._assumir(financeiro)
    gestor._desligar(date(2026, 6, 30))
    assert not gestor.ativo
    assert financeiro.gestor is None
    assert gestor.setor_gerido is None
