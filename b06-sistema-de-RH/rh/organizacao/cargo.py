"""A classe Cargo, com a faixa salarial de cada função."""

from decimal import Decimal

from rh.excecoes import FaixaSalarialInvalida
from rh.formatacao import formatar_moeda


class Cargo:
    """Uma função da empresa, como 'Analista de dados', e quanto ela paga.

    A faixa salarial só muda por definir_faixa(), que confere se ela faz
    sentido. Por isso, o mínimo e o máximo são só de leitura.
    """

    def __init__(self, nome: str, salario_minimo: Decimal,
                 salario_maximo: Decimal):
        """Cria o cargo e confere a faixa salarial."""

        self.nome = nome.strip()
        self.definir_faixa(salario_minimo, salario_maximo)

    @property
    def salario_minimo(self) -> Decimal:
        """O menor salário que o cargo aceita."""

        return self._salario_minimo

    @property
    def salario_maximo(self) -> Decimal:
        """O maior salário que o cargo aceita."""

        return self._salario_maximo

    @staticmethod
    def conferir_faixa(minimo: Decimal,
                       maximo: Decimal) -> tuple[Decimal, Decimal]:
        """Confere se a faixa faz sentido, sem mudar nenhum cargo.

        Devolve o mínimo e o máximo convertidos para Decimal. É estático
        porque não depende de um cargo: serve para conferir uma faixa
        antes de aplicá-la.
        """

        minimo, maximo = Decimal(minimo), Decimal(maximo)
        if minimo <= 0:
            raise FaixaSalarialInvalida("o salário mínimo precisa ser "
                                        "maior que zero")
        if minimo > maximo:
            raise FaixaSalarialInvalida(
                f"o mínimo ({formatar_moeda(minimo)}) é maior que o máximo "
                f"({formatar_moeda(maximo)})")
        return minimo, maximo

    def definir_faixa(self, minimo: Decimal, maximo: Decimal):
        """Troca a faixa salarial, depois de conferir se ela faz sentido."""

        minimo, maximo = self.conferir_faixa(minimo, maximo)
        self._salario_minimo = minimo
        self._salario_maximo = maximo

    def aceita_salario(self, valor: Decimal) -> bool:
        """Diz se o valor está dentro da faixa salarial do cargo."""

        return self.salario_minimo <= valor <= self.salario_maximo

    def __str__(self) -> str:
        """'Analista de dados (R$ 3.000,00 a R$ 5.000,00)'."""

        return (f"{self.nome} ({formatar_moeda(self.salario_minimo)} a "
                f"{formatar_moeda(self.salario_maximo)})")

    def __repr__(self) -> str:
        """Texto para o programador, mostrado nos testes."""

        return f"Cargo({self.nome!r})"
