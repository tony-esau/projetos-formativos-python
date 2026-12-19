"""O pedido de reajuste: o analista pede, e a gerência aprova ou recusa."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from rh.formatacao import formatar_moeda
from rh.solicitacao import Solicitacao

if TYPE_CHECKING:
    from rh.organizacao.cargo import Cargo


class SolicitacaoReajuste(Solicitacao):
    """Um novo salário, e talvez um novo cargo, esperando aprovação.

    Guarda a matrícula, e não o objeto do funcionário: se a pessoa for
    promovida antes da aprovação, o objeto muda, mas a matrícula não.
    Como as férias e os atestados, herda o ciclo de status.
    """

    def __init__(self, matricula: int, nome: str, salario_atual: Decimal,
                 novo_salario: Decimal, justificativa: str,
                 novo_cargo: Cargo | None, data_pedido: date,
                 solicitado_por: int | None):
        """Cria o pedido. As regras são conferidas pelo AnalistaRH."""

        super().__init__()
        self.matricula = matricula
        self.nome = nome
        self.salario_atual = Decimal(salario_atual)
        self.novo_salario = Decimal(novo_salario)
        self.justificativa = justificativa
        self.novo_cargo = novo_cargo
        self.data_pedido = data_pedido
        self.solicitado_por = solicitado_por

    def percentual(self) -> Decimal:
        """O aumento em porcentagem, com uma casa decimal."""

        aumento = (self.novo_salario / self.salario_atual - 1) * 100
        return aumento.quantize(Decimal("0.1"))

    def __str__(self) -> str:
        """'Ana Souza: R$ 4.000,00 → R$ 4.400,00 (+10,0%), pendente'."""

        cargo = f", como {self.novo_cargo.nome}" if self.novo_cargo else ""
        # :+ mostra o sinal sempre; a vírgula é o separador brasileiro.
        percentual = f"{self.percentual():+}".replace(".", ",")
        return (f"{self.nome}: {formatar_moeda(self.salario_atual)} → "
                f"{formatar_moeda(self.novo_salario)} ({percentual}%)"
                f"{cargo}, {self.status.value.lower()}")
