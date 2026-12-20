"""Benefícios ligados às pessoas e ao holerite."""

from decimal import Decimal as D

import pytest

from rh.beneficios.beneficio import BeneficioFixo, ValeTransporte
from rh.excecoes import BeneficioInvalido
from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.vinculo import VinculoCLT, VinculoPJ
from rh.pessoas.evento_historico import TipoEvento

PLANO = BeneficioFixo("Plano de saúde", D("450"), D("80"))


def test_conceder_e_retirar(analista, ana):
    analista.conceder_beneficio(ana, PLANO)
    assert ana.beneficios() == [PLANO]
    assert ana.historico()[-1].tipo is TipoEvento.BENEFICIO
    analista.retirar_beneficio(ana, "Plano de saúde")
    assert ana.beneficios() == []
    assert ana.historico()[-1].descricao.startswith("Benefício retirado")


def test_mesmo_beneficio_duas_vezes(analista, ana):
    analista.conceder_beneficio(ana, PLANO)
    with pytest.raises(BeneficioInvalido, match="já recebe"):
        analista.conceder_beneficio(
            ana, BeneficioFixo("Plano de saúde", D("300")))


def test_retirar_o_que_nao_tem(analista, ana):
    with pytest.raises(BeneficioInvalido, match="não recebe"):
        analista.retirar_beneficio(ana, "Plano de saúde")


def test_vale_transporte_so_para_clt(analista, ana):
    analista.alterar_vinculo(ana, VinculoPJ())
    with pytest.raises(BeneficioInvalido, match="só para CLT"):
        analista.conceder_beneficio(ana, ValeTransporte(D("12")))


def test_sair_da_clt_com_vale_transporte(analista, ana):
    analista.conceder_beneficio(ana, ValeTransporte(D("12")))
    with pytest.raises(BeneficioInvalido, match="Retire o vale"):
        analista.alterar_vinculo(ana, VinculoPJ())
    assert ana.vinculo == VinculoCLT()


def test_descontos_no_holerite_sem_mudar_os_tributos(analista, ana):
    calculadora = CalculadoraFolha.para(Competencia(2026, 3))
    antes = calculadora.calcular_holerite(ana, Competencia(2026, 3))
    analista.conceder_beneficio(ana, ValeTransporte(D("12")))
    analista.conceder_beneficio(ana, PLANO)
    depois = calculadora.calcular_holerite(ana, Competencia(2026, 3))
    descricoes = [i.descricao for i in depois.itens()]
    assert descricoes[-3:] == ["Vale-transporte", "Plano de saúde",
                               "FGTS (8%)"]
    # 6% de 4.000 = 240, menor que o custo de 264; mais os 80 do plano.
    assert antes.liquido() - depois.liquido() == D("320")
    inss = [i.valor for i in depois.itens() if i.descricao == "INSS"]
    assert inss == [i.valor for i in antes.itens() if i.descricao == "INSS"]


def test_promocao_mantem_os_beneficios(empresa, gerente, analista, ana):
    analista.conceder_beneficio(ana, PLANO)
    gestora = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    assert gestora.beneficios() == [PLANO]
