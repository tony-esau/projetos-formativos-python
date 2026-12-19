"""Um pedido de férias: começa pendente e o gestor aprova ou recusa."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

from rh.excecoes import PeriodoDeFeriasInvalido
from rh.solicitacao import Solicitacao, StatusSolicitacao

if TYPE_CHECKING:
    from rh.ferias.periodo_aquisitivo import PeriodoAquisitivo


class SolicitacaoFerias(Solicitacao):
    """Férias de tantos dias a partir de um dia, por conta de um período.

    Herda de Solicitacao todo o ciclo de status (aprovar, recusar,
    cancelar) e acrescenta as datas.
    """

    def __init__(self, periodo: PeriodoAquisitivo, inicio: date, dias: int,
                 data_pedido: date):
        """Cria o pedido. As regras são conferidas pelo ControleFerias."""

        super().__init__()
        self._periodo = periodo
        self._inicio = inicio
        self._dias = dias
        self._data_pedido = data_pedido

    @property
    def periodo(self) -> PeriodoAquisitivo:
        """O período aquisitivo de onde saem os dias."""

        return self._periodo

    @property
    def inicio(self) -> date:
        """O primeiro dia de férias."""

        return self._inicio

    @property
    def dias(self) -> int:
        """Quantos dias corridos."""

        return self._dias

    @property
    def data_pedido(self) -> date:
        """O dia em que o pedido foi feito."""

        return self._data_pedido

    def fim(self) -> date:
        """O último dia de férias."""

        return self._inicio + timedelta(days=self._dias - 1)

    def inclui(self, dia: date) -> bool:
        """True se o dia cai dentro destas férias."""

        return self._inicio <= dia <= self.fim()

    def sobrepoe(self, inicio: date, fim: date) -> bool:
        """True se as datas dadas se cruzam com estas férias."""

        return inicio <= self.fim() and self._inicio <= fim

    def cancelar(self, por: int | None = None, hoje: date | None = None):
        """Cancela, mas não férias aprovadas que já começaram.

        Sobrescreve o cancelar da Solicitacao: acrescenta uma regra e
        depois chama o original com super().
        """

        hoje = hoje or date.today()
        if (self.status is StatusSolicitacao.APROVADA
                and self._inicio <= hoje):
            raise PeriodoDeFeriasInvalido(
                "Férias que já começaram não podem ser canceladas.")
        super().cancelar(por)

    def __str__(self) -> str:
        """'05/01/2026 a 24/01/2026 (20 dias, pendente)'."""

        return (f"{self._inicio:%d/%m/%Y} a {self.fim():%d/%m/%Y} "
                f"({self._dias} dias, {self.status.value.lower()})")
