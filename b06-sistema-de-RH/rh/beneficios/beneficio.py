"""Os benefícios e a parte que o funcionário paga de cada um.

O custo para a empresa entra nos relatórios; no holerite, aparece só o
desconto do funcionário, quando há.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal

from rh.dinheiro import centavos
from rh.excecoes import BeneficioInvalido
from rh.folha.item_holerite import ItemHolerite, desconto
from rh.formatacao import formatar_moeda

# Vale-transporte: o empregado paga até 6% do salário básico, e nunca
# mais do que o próprio benefício (Lei 7.418/1985, Decreto 10.854/2021).
PERCENTUAL_VALE_TRANSPORTE = Decimal("0.06")


class Beneficio(ABC):
    """Um benefício: tem um nome, um custo e um desconto no salário."""

    CHAVE = ""

    def __init__(self, nome: str):
        """Guarda o nome, que identifica o benefício no funcionário."""

        if not nome or not nome.strip():
            raise BeneficioInvalido("O benefício precisa de um nome.")
        self.nome = nome.strip()

    @abstractmethod
    def custo_mensal(self) -> Decimal:
        """Quanto o benefício custa por mês, no total."""

    @abstractmethod
    def desconto_funcionario(self, salario: Decimal) -> Decimal:
        """Quanto sai do salário da pessoa."""

    def custo_empresa(self, salario: Decimal) -> Decimal:
        """O custo menos o que o funcionário paga."""

        return self.custo_mensal() - self.desconto_funcionario(salario)

    def descontos(self, salario: Decimal) -> list[ItemHolerite]:
        """A linha do holerite, se houver desconto."""

        valor = self.desconto_funcionario(salario)
        return [desconto(self.nome, valor)] if valor > 0 else []

    @abstractmethod
    def para_dict(self) -> dict:
        """Os dados para gravar no arquivo, com a CHAVE do tipo."""


class ValeTransporte(Beneficio):
    """Vale-transporte: o custo é a passagem do dia vezes os dias úteis."""

    CHAVE = "VT"

    def __init__(self, valor_diario: Decimal, dias: int = 22):
        """valor_diario: o gasto com passagens num dia de ida e volta."""

        super().__init__("Vale-transporte")
        valor_diario = Decimal(valor_diario)
        if valor_diario <= 0 or not 1 <= dias <= 31:
            raise BeneficioInvalido("Valor diário ou dias inválidos.")
        self.valor_diario = valor_diario
        self.dias = dias

    def custo_mensal(self) -> Decimal:
        """Passagem do dia × dias de trabalho."""

        return centavos(self.valor_diario * self.dias)

    def desconto_funcionario(self, salario: Decimal) -> Decimal:
        """6% do salário, sem passar do custo do benefício."""

        return min(centavos(salario * PERCENTUAL_VALE_TRANSPORTE),
                   self.custo_mensal())

    def para_dict(self) -> dict:
        """{'tipo': 'VT', 'valor_diario': '...', 'dias': 22}."""

        return {"tipo": self.CHAVE, "valor_diario": str(self.valor_diario),
                "dias": self.dias}

    def __str__(self) -> str:
        """'Vale-transporte (R$ 12,00 × 22 dias)'."""

        return (f"Vale-transporte ({formatar_moeda(self.valor_diario)} × "
                f"{self.dias} dias)")


class BeneficioFixo(Beneficio):
    """Um benefício de valor fixo, com um desconto fixo (pode ser zero).

    Serve para plano de saúde, vale-refeição, auxílio-creche...
    """

    CHAVE = "FIXO"

    def __init__(self, nome: str, valor: Decimal,
                 desconto: Decimal = Decimal("0")):
        """O desconto não pode passar do valor do benefício."""

        super().__init__(nome)
        valor, desconto = Decimal(valor), Decimal(desconto)
        if valor <= 0 or desconto < 0 or desconto > valor:
            raise BeneficioInvalido(
                "O valor precisa ser positivo, e o desconto, entre zero e "
                "o valor.")
        self.valor = valor
        self.desconto = desconto

    def custo_mensal(self) -> Decimal:
        """O valor do benefício."""

        return self.valor

    def desconto_funcionario(self, salario: Decimal) -> Decimal:
        """O desconto fixo, qualquer que seja o salário."""

        return self.desconto

    def para_dict(self) -> dict:
        """{'tipo': 'FIXO', 'nome': ..., 'valor': ..., 'desconto': ...}."""

        return {"tipo": self.CHAVE, "nome": self.nome,
                "valor": str(self.valor), "desconto": str(self.desconto)}

    def __str__(self) -> str:
        """'Plano de saúde (R$ 450,00, desconto de R$ 80,00)'."""

        return (f"{self.nome} ({formatar_moeda(self.valor)}, desconto de "
                f"{formatar_moeda(self.desconto)})")


def beneficio_de_dict(dados: dict) -> Beneficio:
    """Recria um benefício gravado, pela CHAVE do tipo."""

    if dados["tipo"] == ValeTransporte.CHAVE:
        return ValeTransporte(Decimal(dados["valor_diario"]), dados["dias"])
    if dados["tipo"] == BeneficioFixo.CHAVE:
        return BeneficioFixo(dados["nome"], Decimal(dados["valor"]),
                             Decimal(dados["desconto"]))
    raise ValueError(f"Tipo de benefício desconhecido: {dados['tipo']!r}")
