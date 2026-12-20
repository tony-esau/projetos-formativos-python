"""Horas do banco que viram pagamento, em vez de folga."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from rh.dinheiro import centavos
from rh.folha.competencia import Competencia
from rh.formatacao import formatar_horas

# A jornada de 44 horas por semana dá 220 horas por mês: é o divisor
# usado para achar o valor de uma hora de trabalho.
HORAS_POR_MES = 220
# A hora extra vale pelo menos 50% a mais (Constituição, art. 7º, XVI).
ADICIONAL = Decimal("1.5")


@dataclass(frozen=True)
class PagamentoDeHoras:
    """Uma quantidade de horas do banco paga na folha de um mês."""

    competencia: Competencia
    minutos: int
    registrado_em: date
    registrado_por: int | None = None

    def valor(self, salario: Decimal) -> Decimal:
        """Salário / 220 × 1,5 por hora."""

        hora = Decimal(salario) / HORAS_POR_MES
        return centavos(hora * ADICIONAL * self.minutos / 60)

    def descricao(self) -> str:
        """'Horas extras 50% (3h20)'."""

        return (f"Horas extras 50% "
                f"({formatar_horas(timedelta(minutes=self.minutos))})")
