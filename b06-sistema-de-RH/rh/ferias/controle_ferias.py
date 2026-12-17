"""O controle de férias de um funcionário: períodos, saldo e pedidos."""

from __future__ import annotations

from datetime import date, timedelta

from rh.datas import somar_anos
from rh.excecoes import FeriasSemSaldo, PeriodoDeFeriasInvalido
from rh.ferias.periodo_aquisitivo import PeriodoAquisitivo
from rh.ferias.solicitacao_ferias import SolicitacaoFerias
from rh.solicitacao import StatusSolicitacao

# Dias da semana em que as férias não podem começar: os dois dias antes
# do descanso semanal, que aqui é o domingo (CLT, art. 134, § 3º).
# Em Python, segunda é 0 e domingo é 6.
SEXTA, SABADO = 4, 5
AVISO_PADRAO_EM_DIAS = 60


class ControleFerias:
    """Calcula os períodos aquisitivos e recebe os pedidos de férias.

    Cada funcionário tem o seu. Os períodos são criados conforme o tempo
    passa: só um período completo dá direito a férias.
    """

    def __init__(self, data_admissao: date):
        """Começa sem períodos: ninguém tem férias no primeiro ano."""

        self._admissao = data_admissao
        self._periodos: list[PeriodoAquisitivo] = []

    def atualizar_periodos(self, hoje: date):
        """Cria os períodos que já se completaram até hoje."""

        while True:
            inicio = somar_anos(self._admissao, len(self._periodos))
            # Um período está completo quando o seguinte já começou.
            if somar_anos(inicio, 1) > hoje:
                return
            self._periodos.append(PeriodoAquisitivo(inicio))

    def periodos(self) -> list[PeriodoAquisitivo]:
        """Uma cópia dos períodos, do mais antigo ao mais novo."""

        return list(self._periodos)

    def solicitacoes(self) -> list[SolicitacaoFerias]:
        """Todas as solicitações, de todos os períodos, por data de início.
        """

        todas = [s for p in self._periodos for s in p.solicitacoes()]
        return sorted(todas, key=lambda s: s.inicio)

    def saldo(self, hoje: date | None = None) -> int:
        """Quantos dias ainda podem ser pedidos, somando os períodos."""

        self.atualizar_periodos(hoje or date.today())
        return sum(p.dias_disponiveis() for p in self._periodos)

    def a_vencer(self, hoje: date,
                 aviso_dias: int = AVISO_PADRAO_EM_DIAS
                 ) -> list[PeriodoAquisitivo]:
        """Períodos com dias sobrando cujo prazo acaba em até aviso_dias.
        """

        self.atualizar_periodos(hoje)
        prazo = hoje + timedelta(days=aviso_dias)
        return [p for p in self._periodos
                if p.dias_disponiveis() > 0
                and hoje <= p.limite_para_gozo() <= prazo]

    def vencidos(self, hoje: date) -> list[PeriodoAquisitivo]:
        """Períodos cujo prazo já passou com dias sobrando."""

        self.atualizar_periodos(hoje)
        return [p for p in self._periodos if p.vencido(hoje)]

    def solicitar(self, inicio: date, dias: int,
                  hoje: date | None = None) -> SolicitacaoFerias:
        """Cria um pedido de férias, depois de conferir todas as regras.

        Os dias saem do período mais antigo que ainda tem saldo.
        """

        hoje = hoje or date.today()
        self.atualizar_periodos(hoje)
        self._conferir_datas(inicio, dias, hoje)

        periodo = next((p for p in self._periodos
                        if p.dias_disponiveis() > 0), None)
        if periodo is None:
            raise FeriasSemSaldo("Não há dias de férias disponíveis.")
        if dias > periodo.dias_disponiveis():
            raise FeriasSemSaldo(
                f"O período de {periodo.inicio:%d/%m/%Y} tem só "
                f"{periodo.dias_disponiveis()} dias disponíveis.")
        periodo.conferir_divisao(dias)

        solicitacao = SolicitacaoFerias(periodo, inicio, dias, hoje)
        periodo._adicionar(solicitacao)
        return solicitacao

    def em_ferias(self, dia: date) -> bool:
        """True se há férias aprovadas que incluem o dia."""

        return any(s.inclui(dia)
                   and s.status is StatusSolicitacao.APROVADA
                   for s in self.solicitacoes())

    def _conferir_datas(self, inicio: date, dias: int, hoje: date):
        """Confere as datas do pedido, antes de olhar o saldo."""

        if dias < 1:
            raise PeriodoDeFeriasInvalido("Peça pelo menos 1 dia.")
        if inicio < hoje:
            raise PeriodoDeFeriasInvalido(
                "As férias não podem começar no passado.")
        if inicio.weekday() in (SEXTA, SABADO):
            raise PeriodoDeFeriasInvalido(
                "As férias não podem começar na sexta nem no sábado, os "
                "dois dias antes do descanso semanal.")
        fim = inicio + timedelta(days=dias - 1)
        for outra in self.solicitacoes():
            if outra.ativa and outra.sobrepoe(inicio, fim):
                raise PeriodoDeFeriasInvalido(
                    f"Estas datas se cruzam com as férias de {outra}.")