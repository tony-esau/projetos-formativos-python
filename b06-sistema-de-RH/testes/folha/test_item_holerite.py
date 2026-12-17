from decimal import Decimal as D

import pytest

from rh.folha.item_holerite import (ItemHolerite, TipoItem, desconto,
                                    provento)


def test_atalhos():
    assert provento("Salário", D("10")) == ItemHolerite(
        "Salário", TipoItem.PROVENTO, D("10"))
    assert desconto("INSS", D("1")).tipo is TipoItem.DESCONTO


def test_valor_negativo_nao_existe():
    with pytest.raises(ValueError, match="negativo"):
        desconto("INSS", D("-1"))


def test_texto():
    assert str(provento("Salário", D("4000"))) == \
        "Salário · Provento · R$ 4.000,00"
