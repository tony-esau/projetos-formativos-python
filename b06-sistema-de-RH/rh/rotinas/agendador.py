"""O agendador: as rotinas que o sistema roda sozinho, uma vez por dia.

No diagrama de casos de uso, ele é o ator "Agendador do sistema": não há
uma pessoa por trás. Aqui, o programa chama executar() ao abrir; num
servidor de verdade, um agendador de tarefas faria isso todo dia.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

from rh.excecoes import FuncionarioNaoEncontrado
from rh.ferias.controle_ferias import AVISO_PADRAO_EM_DIAS
from rh.formatacao import formatar_dia
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gestor import Gestor
from rh.ponto.registro_ponto import TipoRegistro
from rh.recrutamento.candidatura import EtapaSeletiva
from rh.recrutamento.vaga import StatusVaga
from rh.rotinas.alerta import PESSOAIS, Alerta, TipoAlerta
from rh.solicitacao import StatusSolicitacao

if TYPE_CHECKING:
    from rh.organizacao.empresa import Empresa
    from rh.pessoas.funcionario import Funcionario

DIAS_PARA_FALTAS = 30
DIAS_PARA_FERIAS_URGENTES = 7
# Por quantos dias uma novidade (meta nova, avaliação) fica nos avisos.
DIAS_DE_NOVIDADE = 7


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
                   self._atestados_pendentes, self._faltas,
                   self._metas_atrasadas, self._novidades_de_desempenho,
                   self._vagas_solicitadas, self._novidades_de_candidatura)
        alertas = []
        for rotina in rotinas:
            alertas += rotina(funcionario, hoje)
        return alertas

    @staticmethod
    def visiveis_para(usuario: Funcionario,
                      alertas: list[Alerta]) -> list[Alerta]:
        """Os alertas que cada papel vê.

        As novidades pessoais (meta nova, avaliação recebida) só a
        própria pessoa vê, e só enquanto não as leu. Das pendências, o
        RH vê todas; o gestor vê as dele e as da equipe; o funcionário
        vê só as dele. Pendência não some ao ser lida: some quando é
        resolvida.
        """

        lidos = usuario.avisos_lidos()
        proprios = [a for a in alertas if a.tipo in PESSOAIS
                    and a.matricula == usuario.matricula
                    and a.chave not in lidos]
        pendencias = [a for a in alertas if a.tipo not in PESSOAIS]
        if isinstance(usuario, AnalistaRH):
            return pendencias + proprios
        matriculas = {usuario.matricula}
        if isinstance(usuario, Gestor):
            matriculas |= {f.matricula for f in usuario.consultar_equipe()}
        return [a for a in pendencias if a.matricula in matriculas] + \
            proprios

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

    def _metas_atrasadas(self, f: Funcionario, hoje: date) -> list[Alerta]:
        """Metas cujo prazo passou sem ninguém dizer se foram atingidas."""

        return [Alerta(TipoAlerta.META_ATRASADA, f.matricula,
                       f"{f.nome}: a meta \"{m.descricao}\" venceu em "
                       f"{m.prazo:%d/%m/%Y} e ainda não foi concluída")
                for m in f.metas_em_andamento() if m.atrasada(hoje)]

    def _novidades_de_desempenho(self, f: Funcionario,
                                 hoje: date) -> list[Alerta]:
        """Metas e avaliações dos últimos dias, para a própria pessoa."""

        desde = hoje - timedelta(days=DIAS_DE_NOVIDADE)

        def recente(dia: date | None) -> bool:
            """True se o dia está entre 'desde' e hoje."""

            return dia is not None and desde <= dia <= hoje

        alertas = [Alerta(TipoAlerta.NOVA_META, f.matricula,
                          f"{f.nome}: {self._nome(m.definida_por)} definiu "
                          f"a meta \"{m.descricao}\", com prazo até "
                          f"{m.prazo:%d/%m/%Y}")
                   for m in f.metas_em_andamento() if recente(m.criada_em)]
        alertas += [Alerta(TipoAlerta.META_CONCLUIDA, f.matricula,
                           f"{f.nome}: a meta \"{m.descricao}\" foi "
                           f"concluída como {m.status.value.lower()}")
                    for m in f.metas() if recente(m.concluida_em)]
        alertas += [Alerta(TipoAlerta.NOVA_AVALIACAO, f.matricula,
                           f"{f.nome}: {self._nome(a.avaliador)} registrou "
                           f"a sua avaliação de {a.ano}, nota "
                           f"{a.nota.value} ({a.nota.descricao.lower()})")
                    for a in f.avaliacoes() if recente(a.data)]
        return alertas

    def _vagas_solicitadas(self, f: Funcionario,
                           hoje: date) -> list[Alerta]:
        """Vagas que esse gestor pediu e o RH ainda não abriu."""

        return [Alerta(TipoAlerta.VAGA_SOLICITADA, f.matricula,
                       f"{f.nome} pediu a vaga {v.codigo} "
                       f"({v.cargo.nome}, {v.setor.nome}) em "
                       f"{v.criada_em:%d/%m/%Y}; falta o RH abrir")
                for v in self._empresa.vagas(StatusVaga.SOLICITADA)
                if v.solicitada_por == f.matricula]

    def _novidades_de_candidatura(self, f: Funcionario,
                                  hoje: date) -> list[Alerta]:
        """Mudanças de etapa recentes nas candidaturas da pessoa."""

        desde = hoje - timedelta(days=DIAS_DE_NOVIDADE)
        alertas = []
        for vaga in self._empresa.vagas():
            c = vaga.candidatura_de(f.cpf)
            if (c is not None and c.candidato is f
                    and c.etapa is not EtapaSeletiva.INSCRITA
                    and desde <= c.ultima_mudanca <= hoje):
                ultimo = c.historico()[-1]
                extra = f" ({ultimo.observacao})" if ultimo.observacao \
                    else ""
                alertas.append(Alerta(
                    TipoAlerta.CANDIDATURA, f.matricula,
                    f"{f.nome}: a sua candidatura à vaga {vaga.codigo} "
                    f"({vaga.cargo.nome}) está em "
                    f"{c.etapa.value.lower()}{extra}"))
        return alertas

    def _nome(self, matricula: int | None) -> str:
        """O nome de quem tem a matrícula, ou 'o RH' se não se sabe."""

        try:
            return self._empresa.buscar_por_matricula(matricula).nome
        except FuncionarioNaoEncontrado:
            return "o RH"
