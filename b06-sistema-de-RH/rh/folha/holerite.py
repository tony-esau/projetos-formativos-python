"""O holerite: o documento do pagamento de uma pessoa num mês."""

from __future__ import annotations

from decimal import Decimal

from rh.folha.competencia import Competencia
from rh.folha.item_holerite import ItemHolerite, TipoItem
from rh.folha.tipo_folha import TipoFolha
from rh.formatacao import formatar_moeda


class Holerite:
    """Os proventos e os descontos de um funcionário numa competência.

    O holerite guarda uma "fotografia" dos dados da pessoa no momento
    do cálculo (nome, cargo, setor, vínculo), e não uma referência ao
    objeto Funcionario. Se a pessoa mudar de setor depois, o holerite
    de um mês antigo continua mostrando o setor daquele mês.
    """

    def __init__(self, competencia: Competencia, matricula: int, nome: str,
                 cargo: str, setor: str, vinculo: str,
                 tipo: TipoFolha = TipoFolha.MENSAL):
        """Cria o holerite vazio, com os dados da pessoa naquele mês."""

        self.competencia = competencia
        self.tipo = tipo
        self.matricula = matricula
        self.nome = nome
        self.cargo = cargo
        self.setor = setor
        self.vinculo = vinculo
        self._itens: list[ItemHolerite] = []

    def adicionar(self, item: ItemHolerite):
        """Acrescenta uma linha."""

        self._itens.append(item)

    def itens(self) -> list[ItemHolerite]:
        """Uma cópia das linhas: proventos, descontos e encargos."""

        # A ordem é a da declaração do Enum. sorted é estável: dentro
        # de cada tipo, a ordem em que as linhas entraram se mantém.
        ordem = list(TipoItem)
        return sorted(self._itens, key=lambda i: ordem.index(i.tipo))

    def _soma(self, tipo: TipoItem) -> Decimal:
        """A soma dos itens de um tipo."""

        return sum((i.valor for i in self._itens if i.tipo is tipo),
                   Decimal("0"))

    def total_proventos(self) -> Decimal:
        """Tudo o que entra."""

        return self._soma(TipoItem.PROVENTO)

    def total_descontos(self) -> Decimal:
        """Tudo o que sai."""

        return self._soma(TipoItem.DESCONTO)

    def total_encargos(self) -> Decimal:
        """O que a empresa paga além (o FGTS, por exemplo)."""

        return self._soma(TipoItem.ENCARGO)

    def liquido(self) -> Decimal:
        """O que a pessoa recebe de fato. Os encargos não entram."""

        return self.total_proventos() - self.total_descontos()

    def __str__(self) -> str:
        """'12/2026: Ana Souza, líquido de R$ 3.498,49' (com o tipo
        entre parênteses, se for o 13º)."""

        tipo = "" if self.tipo is TipoFolha.MENSAL \
            else f" ({self.tipo.value})"
        return (f"{self.competencia}{tipo}: {self.nome}, líquido de "
                f"{formatar_moeda(self.liquido())}")
