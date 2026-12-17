from decimal import Decimal as D

import pytest

from rh.folha.item_holerite import TipoItem
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.vinculo import (VINCULOS, Vinculo, VinculoCLT,
                              VinculoEstagio, VinculoPJ)


@pytest.fixture(scope="module")
def tabelas():
    return TabelasFiscais.do_ano(2026)


def descricoes(itens):
    """As descrições dos itens, na ordem."""

    return [i.descricao for i in itens]


def test_vinculo_abstrato():
    with pytest.raises(TypeError):
        Vinculo()


@pytest.mark.parametrize("vinculo, descricao", [
    (VinculoCLT(), "Salário"),
    (VinculoEstagio(), "Bolsa-auxílio"),
    (VinculoPJ(), "Valor do contrato"),
])
def test_proventos(vinculo, descricao):
    [item] = vinculo.proventos(D("3000"))
    assert item.descricao == descricao
    assert item.tipo is TipoItem.PROVENTO


def test_clt_desconta_inss_e_irrf(tabelas):
    itens = VinculoCLT().descontos(D("8000"), tabelas)
    assert descricoes(itens) == ["INSS", "IRRF"]
    assert itens[0].valor == tabelas.calcular_inss(D("8000"))


def test_clt_ate_5000_so_inss(tabelas):
    assert descricoes(VinculoCLT().descontos(D("4500"), tabelas)) == \
        ["INSS"]


def test_estagio_sem_inss(tabelas):
    assert VinculoEstagio().descontos(D("1500"), tabelas) == []
    assert descricoes(VinculoEstagio().descontos(D("8000"), tabelas)) == \
        ["IRRF"]


def test_pj_sem_descontos(tabelas):
    assert VinculoPJ().descontos(D("20000"), tabelas) == []


def test_mesmo_calculo_para_qualquer_vinculo(tabelas):
    # O polimorfismo na prática: o mesmo laço serve para os três.
    for vinculo in (VinculoCLT(), VinculoEstagio(), VinculoPJ()):
        itens = vinculo.proventos(D("6000")) + vinculo.descontos(
            D("6000"), tabelas)
        assert itens[0].valor == D("6000")


def test_iguais_pela_classe():
    assert VinculoCLT() == VinculoCLT()
    assert VinculoCLT() != VinculoPJ()
    assert len({VinculoCLT(), VinculoCLT(), VinculoPJ()}) == 2
    assert str(VinculoEstagio()) == "Estágio"


def test_codigos_para_o_arquivo():
    assert VINCULOS == {"CLT": VinculoCLT, "ESTAGIO": VinculoEstagio,
                        "PJ": VinculoPJ}
