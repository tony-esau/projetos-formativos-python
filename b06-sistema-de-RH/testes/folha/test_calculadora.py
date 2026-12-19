from datetime import date, datetime, time, timedelta
from decimal import Decimal as D

import pytest

from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.vinculo import VinculoEstagio, VinculoPJ

MARCO = Competencia(2026, 3)


@pytest.fixture(scope="module")
def calculadora():
    return CalculadoraFolha(TabelasFiscais.do_ano(2026))


def descricoes(holerite):
    """As descrições das linhas do holerite."""

    return [i.descricao for i in holerite.itens()]


def trabalhar_o_mes(funcionario, competencia, menos=()):
    """Bate o ponto de todos os dias úteis do mês, menos os dados."""

    funcionario._ponto._restaurar(competencia.primeiro_dia(), [], {})
    dia = competencia.primeiro_dia()
    while dia <= competencia.ultimo_dia():
        if dia.weekday() < 5 and dia not in menos:
            for hora in (8, 12, 13, 17):
                funcionario.bater_ponto(
                    datetime.combine(dia, time(hora)).astimezone())
        dia += timedelta(days=1)


def test_mes_cheio_clt(calculadora, ana):
    holerite = calculadora.calcular_holerite(ana, MARCO)
    assert descricoes(holerite) == ["Salário", "INSS", "FGTS (8%)"]
    assert holerite.total_proventos() == D("4000")
    # O FGTS é da empresa: aparece, mas não muda o líquido.
    assert holerite.total_encargos() == D("320.00")
    # 1.621 × 7,5% + 1.281,84 × 9% + 1.097,16 × 12% = 368,60
    assert holerite.liquido() == D("4000") - D("368.60")
    assert (holerite.nome, holerite.setor, holerite.vinculo) == (
        "Ana Souza", "TI", "CLT")


def test_faltas_descontadas(calculadora, ana):
    trabalhar_o_mes(ana, MARCO, menos=(date(2026, 3, 9),
                                       date(2026, 3, 10)))
    holerite = calculadora.calcular_holerite(ana, MARCO)
    [faltas] = [i for i in holerite.itens() if "Faltas" in i.descricao]
    assert faltas.descricao == "Faltas (2 dia(s))"
    assert faltas.valor == D("266.67")
    # O INSS é calculado depois de tirar as faltas.
    [inss] = [i for i in holerite.itens() if i.descricao == "INSS"]
    assert inss.valor == TabelasFiscais.do_ano(2026).calcular_inss(
        D("3733.33"))


def test_pj_nao_tem_faltas_descontadas(calculadora, davi, ana):
    davi.alterar_vinculo(ana, VinculoPJ())
    trabalhar_o_mes(ana, MARCO, menos=(date(2026, 3, 9),))
    holerite = calculadora.calcular_holerite(ana, MARCO)
    assert descricoes(holerite) == ["Valor do contrato"]


def test_estagio(calculadora, davi, ana):
    davi.alterar_vinculo(ana, VinculoEstagio())
    holerite = calculadora.calcular_holerite(ana, MARCO)
    assert descricoes(holerite) == ["Bolsa-auxílio"]


def test_admissao_no_meio_do_mes(calculadora, empresa, davi):
    bruno = davi.admitir("Bruno Reis", "987.654.321-00",
                         empresa.buscar_cargo("Analista"),
                         empresa.buscar_setor("TI"), D("3000"),
                         date(2026, 3, 21))
    holerite = calculadora.calcular_holerite(bruno, MARCO)
    # De 21 a 31 de março: 11 dias de 30.
    assert descricoes(holerite)[0] == "Salário (11 dias)"
    assert holerite.total_proventos() == D("1100.00")


def test_desligamento_no_meio_do_mes(calculadora, davi, ana):
    davi.desligar(ana, date(2026, 3, 15))
    holerite = calculadora.calcular_holerite(ana, MARCO)
    assert descricoes(holerite)[0] == "Salário (15 dias)"
    assert holerite.total_proventos() == D("2000.00")


def test_fora_do_periodo_nao_tem_holerite(calculadora, davi, ana):
    assert calculadora.calcular_holerite(ana, Competencia(2024, 2)) is None
    davi.desligar(ana, date(2026, 2, 28))
    assert calculadora.calcular_holerite(ana, MARCO) is None


def test_fevereiro_inteiro_conta_30_dias(calculadora, ana):
    holerite = calculadora.calcular_holerite(ana, Competencia(2026, 2))
    assert descricoes(holerite)[0] == "Salário"


def test_dependentes_diminuem_o_irrf(calculadora, carla, davi):
    sem = calculadora.calcular_holerite(carla, MARCO)
    davi.definir_dependentes(carla, 2)
    com = calculadora.calcular_holerite(carla, MARCO)
    assert com.liquido() > sem.liquido()


def test_calculadora_do_ano():
    assert CalculadoraFolha.para(MARCO)._tabelas.ano == 2026
