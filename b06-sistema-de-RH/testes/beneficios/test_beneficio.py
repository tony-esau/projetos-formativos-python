from decimal import Decimal as D

import pytest

from rh.beneficios.beneficio import (Beneficio, BeneficioFixo,
                                     ValeTransporte, beneficio_de_dict)
from rh.excecoes import BeneficioInvalido


def test_beneficio_abstrato():
    with pytest.raises(TypeError):
        Beneficio("x")


@pytest.mark.parametrize("salario, desconto", [
    ("2000", "120.00"),          # 6% de 2.000
    ("4400", "264.00"),          # 6% é exatamente o custo
    ("10000", "264.00"),         # 6% passaria do custo: fica no custo
])
def test_vale_transporte(salario, desconto):
    vt = ValeTransporte(D("12"), 22)
    assert vt.custo_mensal() == D("264.00")
    assert vt.desconto_funcionario(D(salario)) == D(desconto)
    assert vt.custo_empresa(D(salario)) == D("264.00") - D(desconto)


@pytest.mark.parametrize("valor, dias", [("0", 22), ("10", 0), ("10", 32)])
def test_vale_transporte_invalido(valor, dias):
    with pytest.raises(BeneficioInvalido):
        ValeTransporte(D(valor), dias)


def test_beneficio_fixo():
    plano = BeneficioFixo(" Plano de saúde ", D("450"), D("80"))
    assert plano.nome == "Plano de saúde"
    assert plano.desconto_funcionario(D("99999")) == D("80")
    assert plano.custo_empresa(D("1")) == D("370")
    [item] = plano.descontos(D("1"))
    assert (item.descricao, item.valor) == ("Plano de saúde", D("80"))


def test_beneficio_sem_desconto_nao_entra_no_holerite():
    assert BeneficioFixo("Vale-refeição", D("600")).descontos(D("1")) == []


@pytest.mark.parametrize("nome, valor, desconto", [
    ("", "100", "0"), ("x", "0", "0"), ("x", "100", "-1"),
    ("x", "100", "101"),
])
def test_beneficio_fixo_invalido(nome, valor, desconto):
    with pytest.raises(BeneficioInvalido):
        BeneficioFixo(nome, D(valor), D(desconto))


@pytest.mark.parametrize("beneficio", [
    ValeTransporte(D("12.50"), 20),
    BeneficioFixo("Plano de saúde", D("450"), D("80")),
])
def test_ida_e_volta_pelo_dicionario(beneficio):
    volta = beneficio_de_dict(beneficio.para_dict())
    assert type(volta) is type(beneficio)
    assert volta.para_dict() == beneficio.para_dict()


def test_tipo_desconhecido():
    with pytest.raises(ValueError):
        beneficio_de_dict({"tipo": "BONUS"})


def test_textos():
    assert str(ValeTransporte(D("12"), 22)) == \
        "Vale-transporte (R$ 12,00 × 22 dias)"
    assert str(BeneficioFixo("Plano", D("450"), D("80"))) == \
        "Plano (R$ 450,00, desconto de R$ 80,00)"
