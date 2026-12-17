"""O agendador: as rotinas que o sistema roda sozinho, uma vez por dia.

No diagrama de casos de uso, ele é o ator "Agendador do sistema": não há
uma pessoa por trás. Aqui, o programa chama executar() ao abrir; num
servidor de verdade, um agendador de tarefas faria isso todo dia.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

from rh.ferias.controle_ferias import AVISO_PADRAO_EM_DIAS
from rh.formatacao import formatar_dia
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gestor import Gestor
from rh.ponto.registro_ponto import TipoRegistro
from rh.rotinas.alerta import Alerta, TipoAlerta
from rh.solicitacao import StatusSolicitacao

if TYPE_CHECKING:
    from rh.organizacao.empresa import Empresa
    from rh.pessoas.funcionario import Funcionario

DIAS_PARA_FALTAS = 30
DIAS_PARA_FERIAS_URGENTES = 7


class AgendadorRotinas:
    """Atualiza os saldos de férias e junta os alertas da empresa."""

    def __init__(self, empresa: Empresa):
        """Guarda a empresa sobre a qual as rotinas rodam."""

        self._empresa = empresa

    def executar(self, hoje: date | None = None) -> list[Alerta]:
        """Roda todas as rotinas e devolve os alertas, já ordenados."""

        hoje = hoje or date.today()
        self.atualizar_saldos(hoje)
        alertas = []
        for funcionario in self._empresa.funcionarios_ativos():
            alertas += self.alertas_de(funcionario, hoje)
        # Ordena pela posição do tipo no Enum e depois pela matrícula.
        ordem = list(TipoAlerta)
        return sorted(alertas,
                      key=lambda a: (ordem.index(a.tipo), a.matricula))

    def atualizar_saldos(self, hoje: date):
        """Cria os períodos aquisitivos que se completaram até hoje."""

        for funcionario in self._empresa.funcionarios_ativos():
            funcionario.periodos_aquisitivos(hoje)

    def alertas_de(self, funcionario: Funcionario,
                   hoje: date) -> list[Alerta]:
        """Todos os alertas sobre um funcionário."""

        # Cada rotina é um método que devolve uma lista de alertas; a
        # tupla de métodos deixa fácil acrescentar uma rotina nova.
        rotinas = (self._ferias_vencidas, self._ferias_a_vencer,
                   self._ponto_aberto, self._ferias_sem_decisao,
                   self._atestados_pendentes, self._faltas)
        alertas = []
        for rotina in rotinas:
            alertas += rotina(funcionario, hoje)
        return alertas

    @staticmethod
    def visiveis_para(usuario: Funcionario,
                      alertas: list[Alerta]) -> list[Alerta]:
        """Os alertas que cada papel vê.

        O RH vê todos; o gestor vê os dele e os da equipe; o
        funcionário vê só os dele.
        """

        if isinstance(usuario, AnalistaRH):
            return list(alertas)
        matriculas = {usuario.matricula}
        if isinstance(usuario, Gestor):
            matriculas |= {f.matricula for f in usuario.consultar_equipe()}
        return [a for a in alertas if a.matricula in matriculas]

    # ---------------- as rotinas ----------------
    def _ferias_vencidas(self, f: Funcionario, hoje: date) -> list[Alerta]:
        """Um alerta só, somando os períodos cujo prazo passou."""

        vencidos = [p for p in f.periodos_aquisitivos(hoje)
                    if p.vencido(hoje)]
        if not vencidos:
            return []
        dias = sum(p.dias_disponiveis() for p in vencidos)
        return [Alerta(TipoAlerta.FERIAS_VENCIDAS, f.matricula,
                       f"{f.nome}: {dias} dia(s) de {len(vencidos)} "
                       f"período(s) vencido(s), a pagar em dobro (o mais "
                       f"antigo venceu em "
                       f"{vencidos[0].limite_para_gozo():%d/%m/%Y})")]

    def _ferias_a_vencer(self, f: Funcionario, hoje: date) -> list[Alerta]:
        """Períodos com dias sobrando e prazo nos próximos 60 dias."""

        prazo = hoje + timedelta(days=AVISO_PADRAO_EM_DIAS)
        return [Alerta(TipoAlerta.FERIAS_A_VENCER, f.matricula,
                       f"{f.nome}: {p.dias_disponiveis()} dia(s) para "
                       f"tirar até {p.limite_para_gozo():%d/%m/%Y}")
                for p in f.periodos_aquisitivos(hoje)
                if p.dias_disponiveis() > 0
                and hoje <= p.limite_para_gozo() <= prazo]

    def _ponto_aberto(self, f: Funcionario, hoje: date) -> list[Alerta]:
        """Uma entrada de um dia anterior que ficou sem saída."""

        registros = f.registros_ponto()
        if not registros:
            return []
        ultimo = registros[-1]
        if (ultimo.tipo is TipoRegistro.ENTRADA
                and ultimo.quando.date() < hoje):
            return [Alerta(TipoAlerta.PONTO_ABERTO, f.matricula,
                           f"{f.nome}: entrada às {ultimo.quando:%H:%M} de "
                           f"{formatar_dia(ultimo.quando.date())} sem saída;"
                           f" o RH precisa lançar a batida")]
        return []

    def _ferias_sem_decisao(self, f: Funcionario,
                            hoje: date) -> list[Alerta]:
        """Pedidos pendentes que começam em até 7 dias."""

        limite = hoje + timedelta(days=DIAS_PARA_FERIAS_URGENTES)
        return [Alerta(TipoAlerta.FERIAS_SEM_DECISAO, f.matricula,
                       f"{f.nome}: as férias de {s.inicio:%d/%m/%Y} "
                       f"começam em {(s.inicio - hoje).days} dia(s) e "
                       f"ainda não foram decididas")
                for s in f.solicitacoes_ferias()
                if s.status is StatusSolicitacao.PENDENTE
                and s.inicio <= limite]

    def _atestados_pendentes(self, f: Funcionario,
                             hoje: date) -> list[Alerta]:
        """Atestados que esperam o RH."""

        return [Alerta(TipoAlerta.ATESTADO_PENDENTE, f.matricula,
                       f"{f.nome}: atestado de {a.inicio:%d/%m/%Y} "
                       f"esperando validação")
                for a in f.atestados()
                if a.status is StatusSolicitacao.PENDENTE]

    def _faltas(self, f: Funcionario, hoje: date) -> list[Alerta]:
        """Faltas sem justificativa nos últimos 30 dias."""

        ontem = hoje - timedelta(days=1)
        faltas = f.faltas(ontem - timedelta(days=DIAS_PARA_FALTAS), ontem)
        if not faltas:
            return []
        dias = ", ".join(formatar_dia(d) for d in faltas)
        return [Alerta(TipoAlerta.FALTAS, f.matricula,
                       f"{f.nome}: {len(faltas)} falta(s) sem justificativa"
                       f" ({dias})")]
