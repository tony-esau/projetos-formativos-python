from decimal import Decimal as D

from rh.folha.competencia import Competencia
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import desconto, provento


def test_totais_e_ordem():
    holerite = Holerite(Competencia(2026, 3), 1, "Ana", "Analista", "TI",
                        "CLT")
    holerite.adicionar(desconto("INSS", D("300")))
    holerite.adicionar(provento("Salário", D("4000")))
    holerite.adicionar(desconto("Faltas (1 dia(s))", D("133.33")))
    assert holerite.total_proventos() == D("4000")
    assert holerite.total_descontos() == D("433.33")
    assert holerite.liquido() == D("3566.67")
    # Proventos primeiro; os descontos mantêm a ordem em que entraram.
    assert [i.descricao for i in holerite.itens()] == [
        "Salário", "INSS", "Faltas (1 dia(s))"]
    assert str(holerite) == "03/2026: Ana, líquido de R$ 3.566,67"
