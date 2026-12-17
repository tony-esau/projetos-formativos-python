from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import (FaixaSalarialInvalida, FuncionarioNaoEncontrado,
                         PapelInvalido, SalarioForaDaFaixa)
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.gestor import Gestor

CPF_BRUNO = "987.654.321-00"


def test_gerente_tambem_e_analista(gerente):
    assert isinstance(gerente, AnalistaRH)
    assert gerente.papel() == "Gerente de RH"


def test_analista_nao_promove(analista):
    assert not hasattr(analista, "promover_a_gestor")


def test_promover_a_gestor(empresa, gerente, ana):
    financeiro = empresa.buscar_setor("Financeiro")
    gestor = gerente.promover_a_gestor(ana, financeiro)
    assert isinstance(gestor, Gestor)
    assert empresa.buscar_por_matricula(ana.matricula) is gestor
    assert financeiro.gestor is gestor
    assert gestor in financeiro and ana not in financeiro
    assert gestor.historico()[-1].tipo is TipoEvento.PROMOCAO
    assert gestor.historico()[0].tipo is TipoEvento.ADMISSAO


def test_promover_gestor_de_outro_setor(empresa, gerente, ana):
    ti = empresa.buscar_setor("TI")
    gestor = gerente.promover_a_gestor(ana, ti)
    assert gestor.setor.nome == "Financeiro"
    assert gestor.setor_gerido is ti


def test_o_objeto_antigo_nao_e_mais_aceito(empresa, gerente, analista,
                                           ana):
    gerente.promover_a_gestor(ana, empresa.buscar_setor("Financeiro"))
    with pytest.raises(FuncionarioNaoEncontrado):
        analista.reajustar_salario(ana, Decimal("4500"))


def test_so_funcionario_comum_e_promovido(empresa, gerente, analista, ana):
    financeiro = empresa.buscar_setor("Financeiro")
    with pytest.raises(PapelInvalido):
        gerente.promover_a_gestor(analista, financeiro)
    gestor = gerente.promover_a_gestor(ana, financeiro)
    with pytest.raises(PapelInvalido):
        gerente.promover_a_gestor(gestor, financeiro)


def test_novo_gestor_substitui_o_anterior(empresa, gerente, analista,
                                          ana):
    financeiro = empresa.buscar_setor("Financeiro")
    bruno = analista.admitir("Bruno Reis", CPF_BRUNO,
                             empresa.buscar_cargo("Analista"), financeiro,
                             Decimal("4200"))
    primeiro = gerente.promover_a_gestor(ana, financeiro)
    segundo = gerente.promover_a_gestor(bruno, financeiro)
    assert financeiro.gestor is segundo
    assert primeiro.setor_gerido is None


def test_definir_gestor(empresa, gerente, ana):
    gestor = gerente.promover_a_gestor(ana,
                                       empresa.buscar_setor("Financeiro"))
    ti = empresa.buscar_setor("TI")
    gerente.definir_gestor(ti, gestor)
    assert ti.gestor is gestor
    assert empresa.buscar_setor("Financeiro").gestor is None


def test_definir_gestor_exige_um_gestor(empresa, gerente, ana):
    with pytest.raises(PapelInvalido):
        gerente.definir_gestor(empresa.buscar_setor("TI"), ana)


def test_definir_faixa_salarial(empresa, gerente, ana):
    cargo = empresa.buscar_cargo("Analista")
    gerente.definir_faixa_salarial(cargo, Decimal("3500"), Decimal("5500"))
    assert cargo.salario_minimo == Decimal("3500")


def test_faixa_que_deixaria_alguem_de_fora(empresa, gerente, ana):
    cargo = empresa.buscar_cargo("Analista")
    with pytest.raises(SalarioForaDaFaixa):
        gerente.definir_faixa_salarial(cargo, Decimal("4500"),
                                       Decimal("6000"))
    assert cargo.salario_minimo == Decimal("3000")


def test_faixa_invalida_vem_antes(empresa, gerente, ana):
    cargo = empresa.buscar_cargo("Analista")
    with pytest.raises(FaixaSalarialInvalida):
        gerente.definir_faixa_salarial(cargo, Decimal("6000"),
                                       Decimal("5000"))


def test_desligado_nao_impede_nova_faixa(empresa, gerente, analista, ana):
    analista.desligar(ana, date(2026, 6, 30))
    cargo = empresa.buscar_cargo("Analista")
    gerente.definir_faixa_salarial(cargo, Decimal("4500"), Decimal("6000"))
    assert cargo.salario_maximo == Decimal("6000")
