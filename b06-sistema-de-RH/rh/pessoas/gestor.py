"""A classe Gestor: um funcionário que gerencia um setor."""

from __future__ import annotations

from datetime import date

from typing import TYPE_CHECKING

from rh.excecoes import PapelInvalido
from rh.ferias.solicitacao_ferias import SolicitacaoFerias
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.lider import Lider
from rh.recrutamento.vaga import Vaga
from rh.solicitacao import StatusSolicitacao

if TYPE_CHECKING:
    from rh.organizacao.empresa import Empresa


class Gestor(Funcionario, Lider):
    """Um funcionário que gerencia um setor e vê a equipe dele.

    Herda tudo do Funcionario e acrescenta o setor gerido. O setor em
    que ele está lotado e o setor que ele gerencia podem ser diferentes.
    De Lider, herda avaliar, definir_meta e concluir_meta.
    """

    def __init__(self, *args, **kwargs):
        """Recebe os mesmos dados do Funcionario e repassa todos.

        *args junta os argumentos posicionais numa tupla, e **kwargs
        junta os nomeados num dicionário. Com eles, o Gestor não precisa
        repetir a lista inteira de parâmetros do Funcionario.
        """

        super().__init__(*args, **kwargs)
        self._setor_gerido: Setor | None = None

    @classmethod
    def a_partir_de(cls, funcionario: Funcionario) -> Gestor:
        """Cria um Gestor com os dados e o histórico de um Funcionario.

        É um construtor alternativo: recebe a classe (cls) em vez de um
        objeto (self). O novo objeto toma o lugar do antigo no setor;
        quem chama precisa trocá-lo também na Empresa (_substituir).
        """

        funcionario._conferir_ativo()
        gestor = cls(funcionario.nome, funcionario.cpf,
                     funcionario.matricula, funcionario.cargo,
                     funcionario.setor, funcionario.salario,
                     funcionario.data_admissao, funcionario.email,
                     funcionario.telefone)
        # O __init__ já colocou o gestor no setor; agora sai o antigo.
        funcionario.setor.remover(funcionario)
        # O histórico, a senha e as férias continuam os mesmos: o objeto
        # é novo, mas a pessoa é a mesma.
        gestor._historico = funcionario.historico()
        gestor._senha = funcionario._senha
        gestor._ferias = funcionario._ferias
        gestor._ponto = funcionario._ponto
        gestor._vinculo = funcionario._vinculo
        gestor._dependentes_ir = funcionario._dependentes_ir
        gestor._beneficios = funcionario._beneficios
        gestor._atestados = funcionario._atestados
        gestor._afastamentos = funcionario._afastamentos
        gestor._avaliacoes = funcionario._avaliacoes
        gestor._metas = funcionario._metas
        gestor._treinamentos = funcionario._treinamentos
        # As faltas passam a ser contadas pelo objeto novo.
        gestor._ferias._trocar_contador(gestor._contar_faltas)
        return gestor

    @property
    def setor_gerido(self) -> Setor | None:
        """O setor que ele gerencia, ou None."""

        return self._setor_gerido

    def papel(self) -> str:
        """Sobrescreve o papel() do Funcionario."""

        return "Gestor"

    def consultar_equipe(self) -> list[Funcionario]:
        """Os funcionários do setor gerido, sem contar o próprio gestor."""

        if self._setor_gerido is None:
            return []
        return [f for f in self._setor_gerido.funcionarios()
                if f is not self]

    def ferias_pendentes(self) -> list[tuple[Funcionario,
                                             SolicitacaoFerias]]:
        """Os pedidos de férias da equipe que esperam decisão.

        Cada item é um par (funcionário, pedido): uma tupla.
        """

        return [(f, s) for f in self.consultar_equipe()
                for s in f.solicitacoes_ferias()
                if s.status is StatusSolicitacao.PENDENTE]

    def aprovar_ferias(self, funcionario: Funcionario,
                       solicitacao: SolicitacaoFerias):
        """Aprova as férias de alguém da equipe."""

        self._conferir_equipe(funcionario)
        funcionario._decidir_ferias(solicitacao, True, por=self.matricula)

    def recusar_ferias(self, funcionario: Funcionario,
                       solicitacao: SolicitacaoFerias, motivo: str):
        """Recusa as férias de alguém da equipe, com o motivo."""

        self._conferir_equipe(funcionario)
        funcionario._decidir_ferias(solicitacao, False, motivo,
                                    por=self.matricula)

    def justificar_falta(self, funcionario: Funcionario, dia: date,
                         motivo: str):
        """Justifica a falta de alguém da equipe (atestado, por exemplo).
        """

        self._conferir_equipe(funcionario)
        funcionario._justificar_falta(dia, motivo, por=self.matricula)

    def solicitar_vaga(self, empresa: Empresa, cargo: Cargo,
                       descricao: str, interna: bool = False,
                       hoje: date | None = None) -> Vaga:
        """Pede ao RH uma vaga para o setor que gerencia.

        O gestor não guarda a empresa, então ela vem como parâmetro:
        o pedido é feito à empresa, que dá o código da vaga.
        """

        empresa.conferir_funcionario(self)
        self._conferir_ativo()
        if self._setor_gerido is None:
            raise PapelInvalido("Você ainda não gerencia nenhum setor.")
        empresa.conferir_cargo(cargo)
        vaga = Vaga(empresa.proximo_codigo_de_vaga(), cargo,
                    self._setor_gerido, descricao, interna,
                    hoje or date.today(), self.matricula)
        empresa.adicionar_vaga(vaga)
        empresa.registrar_evento(TipoEvento.VAGA,
                                 f"Vaga pedida: {vaga}", self.matricula)
        return vaga

    def liderados(self) -> list[Funcionario]:
        """Quem ele avalia: a equipe do setor gerido."""

        return self.consultar_equipe()

    def _conferir_liderado(self, funcionario: Funcionario):
        """Para o Lider: só a equipe dele."""

        self._conferir_equipe(funcionario)

    def _conferir_equipe(self, funcionario: Funcionario):
        """Levanta PapelInvalido se a pessoa não é da equipe dele."""

        self._conferir_ativo()
        if funcionario not in self.consultar_equipe():
            raise PapelInvalido(
                f"{funcionario.nome} não é da equipe de {self.nome}.")

    def _assumir(self, setor: Setor):
        """Passa a gerenciar o setor, atualizando os dois lados."""

        self._conferir_ativo()
        self._deixar_setor()
        if setor.gestor is not None:
            setor.gestor._deixar_setor()
        setor.gestor = self
        self._setor_gerido = setor

    def _deixar_setor(self):
        """Deixa de gerenciar o setor atual, se houver um."""

        if self._setor_gerido is not None:
            self._setor_gerido.gestor = None
            self._setor_gerido = None

    def _desligar(self, data: date | None = None, por: int | None = None):
        """Desliga como qualquer funcionário e libera o setor gerido.

        Sobrescreve o método do Funcionario, mas chama o original com
        super() para não repetir o que ele já faz.
        """

        super()._desligar(data, por)
        self._deixar_setor()
