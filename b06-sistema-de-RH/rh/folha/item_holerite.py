"""Uma linha do holerite: um provento (entra), um desconto (sai) ou
um encargo (o que a empresa paga além do salário, como o FGTS)."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from rh.formatacao import formatar_moeda


class TipoItem(Enum):
    """Se o valor soma, subtrai ou não mexe no líquido.

    O encargo aparece no holerite só para informar: é a empresa que
    paga, e o líquido da pessoa não muda.
    """

    PROVENTO = "Provento"
    DESCONTO = "Desconto"
    ENCARGO = "Encargo da empresa"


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
        """'Salário (provento): R$ 4.000,00'."""

        return (f"{self.descricao} ({self.tipo.value.lower()}): "
                f"{formatar_moeda(self.valor)}")


def provento(descricao: str, valor: Decimal) -> ItemHolerite:
    """Atalho para criar um provento."""

    return ItemHolerite(descricao, TipoItem.PROVENTO, Decimal(valor))


def desconto(descricao: str, valor: Decimal) -> ItemHolerite:
    """Atalho para criar um desconto."""

    return ItemHolerite(descricao, TipoItem.DESCONTO, Decimal(valor))


def encargo(descricao: str, valor: Decimal) -> ItemHolerite:
    """Atalho para criar um encargo da empresa."""

    return ItemHolerite(descricao, TipoItem.ENCARGO, Decimal(valor))
