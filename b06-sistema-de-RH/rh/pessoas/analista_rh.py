"""A classe AnalistaRH: o funcionário que faz as rotinas do RH."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from rh.excecoes import CompetenciaInvalida, CpfDuplicado, PapelInvalido
from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.folha_pagamento import FolhaDePagamento
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.folha.vinculo import Vinculo
from rh.formatacao import formatar_moeda
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor
from rh.ponto.afastamento import Afastamento, TipoAfastamento
from rh.ponto.atestado import Atestado
from rh.solicitacao import StatusSolicitacao

if TYPE_CHECKING:
    from rh.organizacao.empresa import Empresa


class AnalistaRH(Funcionario):
    """Um funcionário do RH: admite, desliga, transfere e reajusta.

    Ele é quem chama os métodos protegidos do Funcionario. Antes de
    mudar qualquer coisa, confere se o funcionário, o setor e o cargo
    são da empresa dele. Em toda mudança, informa a própria matrícula
    (por=self.matricula), para o registro dizer quem fez.
    """

    def __init__(self, empresa: Empresa, *args, **kwargs):
        """Recebe a empresa em que trabalha e os dados de funcionário."""

        super().__init__(*args, **kwargs)
        self._empresa = empresa

    def papel(self) -> str:
        """Sobrescreve o papel() do Funcionario."""

        return "Analista de RH"

    # ---------------- admissão e desligamento ----------------
    def admitir(self, nome: str, cpf: str, cargo: Cargo, setor: Setor,
                salario: Decimal, data_admissao: date | None = None,
                email: str | None = None, telefone: str | None = None,
                vinculo: Vinculo | None = None) -> Funcionario:
        """Admite e cadastra um funcionário, com a próxima matrícula.

        Confere tudo o que depende da empresa ANTES de criar o
        Funcionario, porque o __init__ dele já o coloca no setor.
        """

        self._empresa.conferir_setor(setor)
        self._empresa.conferir_cargo(cargo)
        if self._empresa.cpf_em_uso(cpf):
            raise CpfDuplicado(f"Já existe um funcionário ativo com o CPF "
                               f"de {nome}")
        funcionario = Funcionario(nome, cpf,
                                  self._empresa.proxima_matricula(), cargo,
                                  setor, salario, data_admissao, email,
                                  telefone, registrado_por=self.matricula,
                                  vinculo=vinculo)
        self._empresa.adicionar_funcionario(funcionario)
        return funcionario

    def desligar(self, funcionario: Funcionario, data: date | None = None):
        """Desliga o funcionário. Os dados e o histórico continuam."""

        self._empresa.conferir_funcionario(funcionario)
        # Guardado antes: o desligamento de um gestor libera o setor.
        gerido = (funcionario.setor_gerido
                  if isinstance(funcionario, Gestor) else None)
        funcionario._desligar(data, por=self.matricula)
        if gerido is not None:
            self._empresa.registrar_evento(
                TipoEvento.GESTAO_DE_SETOR,
                f"Setor {gerido.nome} ficou sem gestor: {funcionario.nome} "
                f"foi desligado(a)", self.matricula)

    def redefinir_senha(self, funcionario: Funcionario):
        """Apaga a senha de quem esqueceu: no próximo acesso, a pessoa
        cria uma nova.
        """

        self._empresa.conferir_funcionario(funcionario)
        funcionario._conferir_ativo()
        funcionario._apagar_senha(por=self.matricula)

    # ---------------- mudanças ----------------
    def alterar_cargo(self, funcionario: Funcionario, cargo: Cargo,
                      salario: Decimal | None = None):
        """Troca o cargo e, se informado, o salário."""

        self._empresa.conferir_funcionario(funcionario)
        self._empresa.conferir_cargo(cargo)
        funcionario._mudar_cargo(cargo, salario, por=self.matricula)

    def definir_dependentes(self, funcionario: Funcionario,
                            quantidade: int):
        """Troca a quantidade de dependentes para o IRRF."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario._definir_dependentes(quantidade, por=self.matricula)

    # ---------------- folha de pagamento ----------------
    def gerar_folha(self, competencia: Competencia,
                    calculadora: CalculadoraFolha | None = None,
                    hoje: date | None = None) -> FolhaDePagamento:
        """Calcula a folha do mês e a guarda como rascunho.

        Pode ser chamada de novo enquanto a folha for rascunho: a nova
        substitui a anterior.
        """

        hoje = hoje or date.today()
        if competencia > Competencia.de_data(hoje):
            raise CompetenciaInvalida(
                f"A folha de {competencia} ainda não pode ser gerada.")
        existente = self._empresa.folha_de(competencia)
        if existente is not None:
            existente.conferir_rascunho()
        folha = FolhaDePagamento.gerar(self._empresa, competencia,
                                       calculadora)
        folha.gerada_por = self.matricula
        self._empresa.guardar_folha(folha)
        self._empresa.registrar_evento(
            TipoEvento.FOLHA,
            f"Folha de {competencia} gerada: {len(folha.holerites())} "
            f"holerite(s), líquido de "
            f"{formatar_moeda(folha.total_liquido())}", self.matricula)
        return folha

    def marcar_folha_como_paga(self, competencia: Competencia):
        """Registra que a folha aprovada foi paga."""

        folha = self._folha(competencia)
        folha.marcar_como_paga(self.matricula)
        self._empresa.registrar_evento(
            TipoEvento.FOLHA, f"Folha de {competencia} paga",
            self.matricula)

    def _folha(self, competencia: Competencia) -> FolhaDePagamento:
        """A folha do mês, ou CompetenciaInvalida se não foi gerada."""

        folha = self._empresa.folha_de(competencia)
        if folha is None:
            raise CompetenciaInvalida(
                f"A folha de {competencia} ainda não foi gerada.")
        return folha

    def alterar_vinculo(self, funcionario: Funcionario, vinculo: Vinculo):
        """Troca o vínculo (de estágio para CLT, por exemplo)."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario._mudar_vinculo(vinculo, por=self.matricula)

    def transferir(self, funcionario: Funcionario, setor: Setor):
        """Muda o funcionário de setor."""

        self._empresa.conferir_funcionario(funcionario)
        self._empresa.conferir_setor(setor)
        funcionario._mudar_setor(setor, por=self.matricula)

    def reajustar_salario(self, funcionario: Funcionario, valor: Decimal):
        """Troca o salário, dentro da faixa do cargo."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario._reajustar(valor, por=self.matricula)

    # ---------------- atestados e afastamentos ----------------
    def atestados_pendentes(self) -> list[tuple[Funcionario, Atestado]]:
        """Os atestados de todos os ativos que esperam validação."""

        return [(f, a) for f in self._empresa.funcionarios_ativos()
                for a in f.atestados()
                if a.status is StatusSolicitacao.PENDENTE]

    def validar_atestado(self, funcionario: Funcionario, atestado: Atestado,
                         tipo: TipoAfastamento = TipoAfastamento.DOENCA
                         ) -> Afastamento:
        """Aceita o atestado, que vira um afastamento."""

        self._conferir_atestado_de_outro(funcionario)
        return funcionario._decidir_atestado(atestado, True, tipo,
                                             por=self.matricula)

    def recusar_atestado(self, funcionario: Funcionario, atestado: Atestado,
                         motivo: str):
        """Recusa o atestado, com o motivo (ilegível, fora do prazo...)."""

        self._conferir_atestado_de_outro(funcionario)
        funcionario._decidir_atestado(atestado, False, motivo=motivo,
                                      por=self.matricula)

    def registrar_afastamento(self, funcionario: Funcionario,
                              tipo: TipoAfastamento, inicio: date,
                              fim: date) -> Afastamento:
        """Registra um afastamento sem atestado (uma licença, por
        exemplo).
        """

        self._empresa.conferir_funcionario(funcionario)
        return funcionario._afastar(tipo, inicio, fim, por=self.matricula)

    def lancar_batida(self, funcionario: Funcionario, quando: datetime):
        """Lança uma batida esquecida, com a hora informada."""

        self._empresa.conferir_funcionario(funcionario)
        if funcionario is self:
            raise PapelInvalido("Ninguém lança batida no próprio ponto.")
        return funcionario._lancar_batida(quando, por=self.matricula)

    def _conferir_atestado_de_outro(self, funcionario: Funcionario):
        """Ninguém valida o próprio atestado."""

        self._empresa.conferir_funcionario(funcionario)
        if funcionario is self:
            raise PapelInvalido("Ninguém valida o próprio atestado.")

    # ---------------- cadastros ----------------
    def cadastrar_setor(self, nome: str) -> Setor:
        """Cria e cadastra um setor novo."""

        setor = Setor(nome)
        self._empresa.adicionar_setor(setor)
        self._empresa.registrar_evento(TipoEvento.CADASTRO_DE_SETOR,
                                       f"Setor {setor.nome} cadastrado",
                                       self.matricula)
        return setor

    def cadastrar_cargo(self, nome: str, minimo: Decimal,
                        maximo: Decimal) -> Cargo:
        """Cria e cadastra um cargo novo."""

        cargo = Cargo(nome, minimo, maximo)
        self._empresa.adicionar_cargo(cargo)
        self._empresa.registrar_evento(
            TipoEvento.CADASTRO_DE_CARGO,
            f"Cargo {cargo.nome} cadastrado, com faixa de "
            f"{formatar_moeda(cargo.salario_minimo)} a "
            f"{formatar_moeda(cargo.salario_maximo)}", self.matricula)
        return cargo

    def consultar_historico(
            self, funcionario: Funcionario) -> list[EventoHistorico]:
        """O histórico completo de um funcionário da empresa."""

        self._empresa.conferir_funcionario(funcionario)
        return funcionario.historico()
