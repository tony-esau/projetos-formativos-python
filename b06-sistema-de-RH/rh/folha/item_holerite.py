"""Uma linha do holerite: um provento (entra) ou um desconto (sai)."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from rh.formatacao import formatar_moeda


class TipoItem(Enum):
    """Se o valor soma ou subtrai no líquido."""

    PROVENTO = "Provento"
    DESCONTO = "Desconto"


@dataclass(frozen=True)
class ItemHolerite:
    """Uma linha do holerite, sempre com valor positivo.

    É o tipo que diz se o valor entra ou sai; o valor em si nunca é
    negativo, para não haver dois jeitos de escrever a mesma coisa.
    """

    descricao: str
    tipo: TipoItem
    valor: Decimal

    def __post_init__(self):
        """Confere se o valor não é negativo."""

        if self.valor < 0:
            raise ValueError(f"Valor negativo em '{self.descricao}'.")

    def __str__(self) -> str:
        """'Salário · Provento · R$ 4.000,00'."""

        return (f"{self.descricao} · {self.tipo.value} · "
                f"{formatar_moeda(self.valor)}")


def provento(descricao: str, valor: Decimal) -> ItemHolerite:
    """Atalho para criar um provento."""

    return ItemHolerite(descricao, TipoItem.PROVENTO, Decimal(valor))


def desconto(descricao: str, valor: Decimal) -> ItemHolerite:
    """Atalho para criar um desconto."""

    return ItemHolerite(descricao, TipoItem.DESCONTO, Decimal(valor))
