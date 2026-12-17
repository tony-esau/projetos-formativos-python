from decimal import Decimal as D

import pytest

from rh.folha.tabela_progressiva import (FaixaTabela, TabelaComDeducao,
                                         TabelaPorFaixas,
                                         TabelaProgressiva)

INSS = TabelaPorFaixas("INSS", [
    FaixaTabela(D("1621.00"), D("0.075")),
    FaixaTabela(D("2902.84"), D("0.09")),
    FaixaTabela(D("4354.27"), D("0.12")),
    FaixaTabela(D("8475.55"), D("0.14")),
])
IRRF = TabelaComDeducao("IRRF", [
    FaixaTabela(D("2428.80"), D("0"), D("0")),
    FaixaTabela(D("2826.65"), D("0.075"), D("182.16")),
    FaixaTabela(D("3751.05"), D("0.15"), D("394.16")),
    FaixaTabela(D("4664.68"), D("0.225"), D("675.49")),
    FaixaTabela(None, D("0.275"), D("908.73")),
])


def test_tabela_abstrata_nao_e_criada():
    with pytest.raises(TypeError):
        TabelaProgressiva("x", [])


def test_faixa_do_json():
    faixa = FaixaTabela.de_dict({"ate": None, "aliquota": "0.275",
                                 "deducao": "908.73"})
    assert faixa == FaixaTabela(None, D("0.275"), D("908.73"))
    assert FaixaTabela.de_dict({"ate": "10", "aliquota": "0.1"}).deducao \
        == 0


def test_faixas_fora_de_ordem():
    with pytest.raises(ValueError, match="fora de ordem"):
        TabelaPorFaixas("x", [FaixaTabela(D("10"), D("0.1")),
                              FaixaTabela(D("5"), D("0.2"))])


@pytest.mark.parametrize("base, inss", [
    ("0", "0.00"),
    ("1000", "75.00"),
    ("1621.00", "121.58"),       # 121,575 arredonda para cima
    ("3000", "248.60"),
    ("5000", "501.51"),
    ("8475.55", "988.09"),       # o teto
    ("20000", "988.09"),         # acima do teto, o mesmo valor
])
def test_inss_por_faixas(base, inss):
    assert INSS.calcular(D(base)) == D(inss)


def test_teto():
    assert INSS.teto() == D("8475.55")


@pytest.mark.parametrize("base, faixa", [
    ("2000", 0), ("2428.80", 0), ("2428.81", 1), ("4664.68", 3),
    ("100000", 4),
])
def test_faixa_do_irrf(base, faixa):
    assert IRRF.faixa_de(D(base)) == IRRF.faixas()[faixa]


@pytest.mark.parametrize("base, irrf", [
    ("2000", "0.00"),
    ("3000", "55.84"),           # 3000 × 15% − 394,16
    ("5264.40", "538.98"),       # o exemplo da Receita, antes da redução
])
def test_irrf_com_deducao(base, irrf):
    assert IRRF.calcular(D(base)) == D(irrf)
