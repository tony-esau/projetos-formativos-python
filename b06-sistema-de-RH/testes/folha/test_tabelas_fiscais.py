import json
from decimal import Decimal as D

import pytest

from rh.excecoes import TabelaFiscalNaoEncontrada
from rh.folha.tabelas_fiscais import (PASTA_TABELAS, ReducaoIRRF,
                                      TabelasFiscais)


@pytest.fixture(scope="module")
def t2026():
    """As tabelas de 2026. scope="module": lidas uma vez por arquivo."""

    return TabelasFiscais.do_ano(2026)


def test_le_o_arquivo_de_2026(t2026):
    assert t2026.ano == 2026
    assert t2026.inss.teto() == D("8475.55")
    assert t2026.deducao_por_dependente == D("189.59")
    assert t2026.reducao.isencao_ate == D("5000.00")


def test_ano_sem_tabela():
    with pytest.raises(TabelaFiscalNaoEncontrada, match="1999"):
        TabelasFiscais.do_ano(1999)


def test_exemplo_da_receita(t2026):
    # Salário de R$ 5.900,00 com INSS de R$ 635,60: o imposto pela
    # tabela é R$ 538,98, a redução é R$ 193,06 e sobram R$ 345,92.
    assert t2026.calcular_irrf(D("5900"), D("635.60")) == D("345.92")


@pytest.mark.parametrize("salario", ["2000", "3500", "4999.99", "5000"])
def test_ate_5000_nao_paga_irrf(t2026, salario):
    inss = t2026.calcular_inss(D(salario))
    assert t2026.calcular_irrf(D(salario), inss) == 0


def test_acima_de_7350_sem_reducao(t2026):
    inss = t2026.calcular_inss(D("10000"))
    base = t2026.base_irrf(D("10000"), inss)
    assert t2026.calcular_irrf(D("10000"), inss) == \
        t2026.irrf.calcular(base)


def test_desconto_simplificado_quando_e_melhor(t2026):
    # INSS baixo: os 607,20 do desconto simplificado valem mais.
    assert t2026.base_irrf(D("3000"), D("100")) == D("2392.80")
    # INSS alto: as deduções valem mais.
    assert t2026.base_irrf(D("10000"), D("988.09")) == D("9011.91")


def test_dependentes_diminuem_a_base(t2026):
    sem = t2026.base_irrf(D("10000"), D("988.09"))
    com = t2026.base_irrf(D("10000"), D("988.09"), dependentes=2)
    assert sem - com == D("379.18")


def test_reducao_nunca_passa_do_imposto():
    reducao = ReducaoIRRF(D("5000"), D("312.89"), D("7350"), D("978.62"),
                          D("0.133145"))
    assert reducao.calcular(D("3000"), D("55.84")) == D("55.84")
    assert reducao.calcular(D("9000"), D("1000")) == 0


def test_ano_sem_reducao(tmp_path, t2026):
    # Um arquivo sem "reducao_irrf", como seria o de 2025.
    dados = json.loads((PASTA_TABELAS / "2026.json")
                       .read_text(encoding="utf-8"))
    del dados["reducao_irrf"]
    (tmp_path / "2025.json").write_text(json.dumps(dados),
                                        encoding="utf-8")
    t2025 = TabelasFiscais.do_ano(2025, pasta=tmp_path)
    assert t2025.reducao is None
    inss = t2025.calcular_inss(D("5000"))
    assert t2025.calcular_irrf(D("5000"), inss) > 0
