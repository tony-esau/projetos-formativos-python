"""Um período aquisitivo: 12 meses de trabalho que dão direito a férias."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta
from typing import TYPE_CHECKING

from rh.datas import somar_anos
from rh.excecoes import PeriodoDeFeriasInvalido

if TYPE_CHECKING:
    from rh.ferias.solicitacao_ferias import SolicitacaoFerias

DIAS_POR_PERIODO = 30
MAXIMO_DE_PARTES = 3
MINIMO_POR_PARTE = 5
MINIMO_DA_MAIOR_PARTE = 14

# Uma função que conta as faltas sem justificativa entre dois dias.
ContadorDeFaltas = Callable[[date, date], int]

# Faltas sem justificativa no período → dias de férias (CLT, art. 130).
# Cada par é (até quantas faltas, quantos dias).
TABELA_DE_FALTAS = [(5, 30), (14, 24), (23, 18), (32, 12)]


class PeriodoAquisitivo:
    """12 meses de trabalho e as férias tiradas por conta deles.

    As férias de um período precisam ser tiradas nos 12 meses seguintes
    ao fim dele (o período concessivo). Depois disso, o período está
    vencido: a pessoa ainda tem direito, mas a empresa paga em dobro.
    """

    def __init__(self, inicio: date,
                 contar_faltas: ContadorDeFaltas | None = None):
        """Cria o período de 12 meses que começa em inicio.

        contar_faltas é uma função que o funcionário entrega para o
        período saber quantas faltas houve nele. Sem ela, não há faltas.
        """

        self._inicio = inicio
        self._fim = somar_anos(inicio, 1) - timedelta(days=1)
        self._contar_faltas = contar_faltas
        self._solicitacoes: list[SolicitacaoFerias] = []

    @staticmethod
    def dias_de_direito(faltas: int) -> int:
        """Quantos dias de férias sobram depois de tantas faltas."""

        for limite, dias in TABELA_DE_FALTAS:
            if faltas <= limite:
                return dias
        return 0

    @property
    def inicio(self) -> date:
        """O primeiro dia do período."""

        return self._inicio

    @property
    def fim(self) -> date:
        """O último dia do período."""

        return self._fim

    def faltas(self) -> int:
        """As faltas sem justificativa dentro do período."""

        if self._contar_faltas is None:
            return 0
        return self._contar_faltas(self._inicio, self._fim)

    @property
    def dias_direito(self) -> int:
        """Quantos dias de férias o período dá, conforme as faltas.

        É calculado na hora: se uma falta for justificada depois, os
        dias voltam sozinhos.
        """

        return self.dias_de_direito(self.faltas())

    def limite_para_gozo(self) -> date:
        """O último dia para as férias deste período terminarem."""

        return somar_anos(self._fim, 1)

    def vencido(self, hoje: date) -> bool:
        """True se o prazo passou e ainda sobram dias."""

        return hoje > self.limite_para_gozo() and self.dias_disponiveis() > 0

    def solicitacoes(self) -> list[SolicitacaoFerias]:
        """Uma cópia das solicitações feitas por conta deste período."""

        return list(self._solicitacoes)

    def dias_usados(self) -> int:
        """Dias já pedidos: as pendentes também contam, como reserva."""

        return sum(s.dias for s in self._solicitacoes if s.ativa)

    def dias_disponiveis(self) -> int:
        """Dias que ainda podem ser pedidos."""

        return self.dias_direito - self.dias_usados()

    def conferir_divisao(self, dias: int):
        """Confere se mais uma parte de dias respeita a divisão da CLT.

        As férias podem ser divididas em até 3 partes. Uma delas precisa
        ter pelo menos 14 dias, e as outras, pelo menos 5 (art. 134).
        """

        partes = [s.dias for s in self._solicitacoes if s.ativa] + [dias]
        restante = self.dias_direito - sum(partes)
        cabe_outra = len(partes) < MAXIMO_DE_PARTES

        if dias < MINIMO_POR_PARTE:
            raise PeriodoDeFeriasInvalido(
                f"Cada parte das férias precisa ter pelo menos "
                f"{MINIMO_POR_PARTE} dias.")
        if len(partes) > MAXIMO_DE_PARTES:
            raise PeriodoDeFeriasInvalido(
                f"As férias podem ser divididas em no máximo "
                f"{MAXIMO_DE_PARTES} partes.")
        if restante and not (cabe_outra and restante >= MINIMO_POR_PARTE):
            raise PeriodoDeFeriasInvalido(
                f"Sobrariam {restante} dias que não formam outra parte "
                f"válida. Peça {restante + dias} dias de uma vez, ou "
                f"deixe pelo menos {MINIMO_POR_PARTE} para depois.")
        if max(partes) < MINIMO_DA_MAIOR_PARTE and not (
                cabe_outra and restante >= MINIMO_DA_MAIOR_PARTE):
            raise PeriodoDeFeriasInvalido(
                f"Uma das partes precisa ter pelo menos "
                f"{MINIMO_DA_MAIOR_PARTE} dias.")

    def _adicionar(self, solicitacao: SolicitacaoFerias):
        """Liga uma solicitação a este período. Só o ControleFerias usa."""

        self._solicitacoes.append(solicitacao)

    def __str__(self) -> str:
        """'10/03/2024 a 09/03/2025 (30 dias, 30 disponíveis)'."""

        return (f"{self._inicio:%d/%m/%Y} a {self._fim:%d/%m/%Y} "
                f"({self.dias_direito} dias, {self.dias_disponiveis()} "
                f"disponíveis)")
