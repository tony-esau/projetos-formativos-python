"""A classe AnalistaRH: o funcionário que faz as rotinas do RH."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from rh.beneficios.beneficio import Beneficio
from rh.desempenho.treinamento import Treinamento
from rh.excecoes import (CandidatoNaoAprovado, CandidaturaInvalida,
                         CompetenciaInvalida, CpfDuplicado, PapelInvalido,
                         TreinamentoInvalido, VagaFechada,
                         VagaNaoEncontrada,
                         ReajusteInvalido, SalarioForaDaFaixa)
from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.folha_pagamento import FolhaDePagamento, StatusFolha
from rh.folha.reajuste import SolicitacaoReajuste
from rh.folha.rescisao import (CalculadoraRescisao, MotivoRescisao,
                               Rescisao)
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import Vinculo
from rh.formatacao import formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor
from rh.ponto.afastamento import Afastamento, TipoAfastamento
from rh.pessoas.candidato import Candidato
from rh.ponto.atestado import Atestado
from rh.ponto.horas_extras import PagamentoDeHoras
from rh.recrutamento.candidatura import Candidatura, EtapaSeletiva
from rh.recrutamento.vaga import StatusVaga, Vaga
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

    def calcular_rescisao(self, funcionario: Funcionario, data: date,
                          motivo: MotivoRescisao,
                          aviso_indenizado: bool = True) -> Rescisao:
        """Calcula a rescisão sem desligar ninguém: é a prévia que o RH
        confere antes de confirmar."""

        self._empresa.conferir_funcionario(funcionario)
        return CalculadoraRescisao(self._empresa).calcular(
            funcionario, data, motivo, aviso_indenizado)

    def rescindir(self, funcionario: Funcionario, data: date,
                  motivo: MotivoRescisao, aviso_indenizado: bool = True,
                  agora: datetime | None = None) -> Rescisao:
        """Calcula a rescisão, desliga a pessoa e guarda o acerto.

        O cálculo vem primeiro: se a data não servir, ninguém é
        desligado. Depois disso, a folha do mês não paga mais o saldo,
        que já está na rescisão.
        """

        calculada = self.calcular_rescisao(funcionario, data, motivo,
                                           aviso_indenizado)
        rescisao = replace(calculada, calculada_por=self.matricula,
                           momento=agora or datetime.now())
        self.desligar(funcionario, data)
        funcionario._registrar_rescisao(rescisao)
        funcionario._registrar_evento(
            TipoEvento.DESLIGAMENTO, f"Rescisão: {rescisao}", data,
            self.matricula)
        return rescisao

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

    # ---------------- benefícios ----------------
    def conceder_beneficio(self, funcionario: Funcionario,
                           beneficio: Beneficio):
        """Dá um benefício a um funcionário."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario._conceder_beneficio(beneficio, por=self.matricula)

    def retirar_beneficio(self, funcionario: Funcionario, nome: str):
        """Tira um benefício de um funcionário, pelo nome."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario._retirar_beneficio(nome, por=self.matricula)

    # ---------------- treinamentos ----------------
    def registrar_treinamento(self, funcionario: Funcionario, nome: str,
                              carga_horaria: int,
                              concluido_em: date | None = None
                              ) -> Treinamento:
        """Registra um treinamento que a pessoa já concluiu."""

        self._empresa.conferir_funcionario(funcionario)
        concluido_em = concluido_em or date.today()
        if concluido_em > date.today():
            raise TreinamentoInvalido(
                "Só se registra um treinamento depois de concluído.")
        treinamento = Treinamento(nome, carga_horaria, concluido_em,
                                  self.matricula)
        funcionario._registrar_treinamento(treinamento)
        return treinamento

    # ---------------- recrutamento ----------------
    def criar_vaga(self, cargo: Cargo, setor: Setor, descricao: str,
                   interna: bool = False, hoje: date | None = None) -> Vaga:
        """Cria uma vaga e já a abre (para setores sem gestor, por
        exemplo)."""

        self._empresa.conferir_cargo(cargo)
        self._empresa.conferir_setor(setor)
        hoje = hoje or date.today()
        vaga = Vaga(self._empresa.proximo_codigo_de_vaga(), cargo, setor,
                    descricao, interna, hoje, self.matricula)
        self._empresa.adicionar_vaga(vaga)
        vaga.abrir(hoje)
        self._empresa.registrar_evento(TipoEvento.VAGA,
                                       f"Vaga criada e aberta: {vaga}",
                                       self.matricula)
        return vaga

    def abrir_vaga(self, vaga: Vaga, hoje: date | None = None):
        """Abre uma vaga pedida por um gestor."""

        self._conferir_vaga(vaga)
        vaga.abrir(hoje)
        self._empresa.registrar_evento(TipoEvento.VAGA,
                                       f"Vaga aberta: {vaga}",
                                       self.matricula)

    def cancelar_vaga(self, vaga: Vaga, motivo: str,
                      hoje: date | None = None):
        """Cancela a vaga; as candidaturas em andamento são encerradas."""

        self._conferir_vaga(vaga)
        vaga.cancelar(motivo, hoje, self.matricula)
        self._empresa.registrar_evento(TipoEvento.VAGA,
                                       f"Vaga cancelada: {vaga} "
                                       f"({vaga.motivo})", self.matricula)

    def cadastrar_candidato(self, nome: str, cpf: str,
                            email: str | None = None,
                            telefone: str | None = None,
                            hoje: date | None = None) -> Candidato:
        """Cadastra alguém de fora para concorrer às vagas externas."""

        if self._empresa.cpf_em_uso(cpf):
            raise CandidaturaInvalida(
                f"{nome} já é funcionário(a): a candidatura é feita pelo "
                f"menu pessoal.")
        candidato = Candidato(nome, cpf, email, telefone, hoje)
        self._empresa.adicionar_candidato(candidato)
        return candidato

    def inscrever(self, candidato: Candidato, vaga: Vaga,
                  hoje: date | None = None) -> Candidatura:
        """Inscreve um candidato de fora numa vaga aberta."""

        self._conferir_vaga(vaga)
        if self._empresa.buscar_candidato(candidato.cpf) is not candidato:
            raise CandidaturaInvalida(
                f"{candidato.nome} não está no cadastro de candidatos.")
        candidatura = Candidatura(candidato, hoje or date.today(),
                                  self.matricula)
        vaga.receber(candidatura)
        return candidatura

    def mover_candidatura(self, candidatura: Candidatura,
                          etapa: EtapaSeletiva, observacao: str = "",
                          hoje: date | None = None):
        """Passa a candidatura para outra etapa da seleção."""

        self._conferir_vaga(candidatura.vaga)
        if etapa is EtapaSeletiva.CONTRATADA:
            raise CandidaturaInvalida(
                "A contratação é feita por contratar(), que também "
                "admite a pessoa.")
        candidatura.avancar(etapa, observacao, self.matricula, hoje)

    def contratar(self, candidatura: Candidatura, salario: Decimal,
                  data_admissao: date | None = None,
                  vinculo: Vinculo | None = None) -> Funcionario:
        """Contrata quem foi aprovado e fecha a vaga.

        De fora: a pessoa é admitida no cargo e no setor da vaga.
        Interna: a pessoa vai para o setor da vaga, e a mudança de
        cargo ou de salário vira um pedido de reajuste para a gerência
        aprovar, como qualquer outro.
        """

        vaga = candidatura.vaga
        self._conferir_vaga(vaga)
        if vaga.status is not StatusVaga.ABERTA:
            raise VagaFechada(f"A vaga {vaga.codigo} não está aberta.")
        if candidatura.etapa is not EtapaSeletiva.APROVADA:
            raise CandidatoNaoAprovado(
                f"{candidatura.candidato.nome} está em "
                f"{candidatura.etapa.value.lower()}: só quem foi aprovado "
                f"pode ser contratado.")
        hoje = data_admissao or date.today()
        if candidatura.interna:
            funcionario = candidatura.candidato
            self._empresa.conferir_funcionario(funcionario)
            novo_cargo = (vaga.cargo if vaga.cargo is not funcionario.cargo
                          else None)
            if novo_cargo or Decimal(salario) != funcionario.salario:
                self.solicitar_reajuste(
                    funcionario, salario,
                    f"Aprovado(a) na seleção da vaga {vaga.codigo}",
                    novo_cargo, hoje)
            if funcionario.setor is not vaga.setor:
                self.transferir(funcionario, vaga.setor)
        else:
            c = candidatura.candidato
            funcionario = self.admitir(c.nome, c.cpf, vaga.cargo,
                                       vaga.setor, salario, data_admissao,
                                       c.email, c.telefone, vinculo)
        candidatura.avancar(EtapaSeletiva.CONTRATADA, "", self.matricula,
                            hoje)
        vaga.preencher(hoje, self.matricula)
        self._empresa.registrar_evento(
            TipoEvento.CONTRATACAO,
            f"{funcionario.nome} contratado(a) pela vaga {vaga.codigo}",
            self.matricula)
        return funcionario

    def _conferir_vaga(self, vaga: Vaga | None):
        """Levanta VagaNaoEncontrada se a vaga não é desta empresa."""

        if vaga is None or \
                self._empresa.buscar_vaga(vaga.codigo) is not vaga:
            raise VagaNaoEncontrada("Essa vaga não é desta empresa.")

    # ---------------- reajustes ----------------
    def solicitar_reajuste(self, funcionario: Funcionario,
                           novo_salario: Decimal, justificativa: str,
                           novo_cargo: Cargo | None = None,
                           hoje: date | None = None) -> SolicitacaoReajuste:
        """Pede um reajuste (ou uma promoção de cargo) à gerência."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario._conferir_ativo()
        if novo_cargo is not None:
            self._empresa.conferir_cargo(novo_cargo)
        if not justificativa or not justificativa.strip():
            raise ReajusteInvalido("Informe a justificativa.")
        if any(r.matricula == funcionario.matricula
               for r in self._empresa.reajustes_pendentes()):
            raise ReajusteInvalido(
                f"Já existe um pedido pendente para {funcionario.nome}.")
        novo_salario = Decimal(novo_salario)
        cargo = novo_cargo or funcionario.cargo
        if novo_salario == funcionario.salario and cargo is funcionario.cargo:
            raise ReajusteInvalido("O pedido não muda nada.")
        if not cargo.aceita_salario(novo_salario):
            raise SalarioForaDaFaixa(
                f"{formatar_moeda(novo_salario)} está fora da faixa de "
                f"{cargo}")
        pedido = SolicitacaoReajuste(
            funcionario.matricula, funcionario.nome, funcionario.salario,
            novo_salario, justificativa.strip(), novo_cargo,
            hoje or date.today(), self.matricula)
        self._empresa.adicionar_reajuste(pedido)
        self._empresa.registrar_evento(TipoEvento.REAJUSTE_SOLICITADO,
                                       f"Reajuste pedido: {pedido}",
                                       self.matricula)
        return pedido

    # ---------------- folha de pagamento ----------------
    def gerar_folha(self, competencia: Competencia,
                    calculadora: CalculadoraFolha | None = None,
                    hoje: date | None = None,
                    tipo: TipoFolha = TipoFolha.MENSAL,
                    provisoria: bool = False) -> FolhaDePagamento:
        """Calcula a folha e a guarda como rascunho.

        Pode ser chamada de novo enquanto a folha for rascunho: a nova
        substitui a anterior. Com provisoria=True, um ano ainda sem
        tabelas usa as do ano anterior, e a folha não pode ser
        aprovada até ser refeita com as tabelas certas.
        """

        hoje = hoje or date.today()
        if competencia > Competencia.de_data(hoje):
            raise CompetenciaInvalida(
                f"A folha de {competencia} ainda não pode ser gerada.")
        if tipo.mes is not None and competencia.mes != tipo.mes:
            raise CompetenciaInvalida(
                f"A {tipo.value.lower()} é paga no mês {tipo.mes}.")
        if tipo is TipoFolha.DECIMO_TERCEIRO_2:
            primeira = self._empresa.folha_de(
                Competencia(competencia.ano, 11), TipoFolha.DECIMO_TERCEIRO_1)
            if primeira is not None and \
                    primeira.status is StatusFolha.RASCUNHO:
                raise CompetenciaInvalida(
                    "A 1ª parcela ainda é rascunho: aprove-a antes, para "
                    "o adiantamento ser descontado certo.")
        existente = self._empresa.folha_de(competencia, tipo)
        if existente is not None:
            existente.conferir_rascunho()
        calculadora = calculadora or CalculadoraFolha.para(competencia,
                                                           provisoria)
        folha = FolhaDePagamento.gerar(self._empresa, competencia,
                                       calculadora, tipo)
        folha.gerada_por = self.matricula
        self._empresa.guardar_folha(folha)
        self._empresa.registrar_evento(
            TipoEvento.FOLHA,
            f"{folha.nome().capitalize()} gerada: "
            f"{len(folha.holerites())} holerite(s), líquido de "
            f"{formatar_moeda(folha.total_liquido())}", self.matricula)
        return folha

    def gerar_decimo_terceiro(self, ano: int, parcela: int,
                              hoje: date | None = None,
                              provisoria: bool = False
                              ) -> FolhaDePagamento:
        """Gera a 1ª (novembro) ou a 2ª (dezembro) parcela do 13º."""

        tipo = {1: TipoFolha.DECIMO_TERCEIRO_1,
                2: TipoFolha.DECIMO_TERCEIRO_2}.get(parcela)
        if tipo is None:
            raise CompetenciaInvalida("O 13º tem só as parcelas 1 e 2.")
        return self.gerar_folha(Competencia(ano, tipo.mes), hoje=hoje,
                                tipo=tipo, provisoria=provisoria)

    def marcar_folha_como_paga(self, competencia: Competencia,
                               tipo: TipoFolha = TipoFolha.MENSAL):
        """Registra que a folha aprovada foi paga."""

        folha = self._folha(competencia, tipo)
        folha.marcar_como_paga(self.matricula)
        self._empresa.registrar_evento(
            TipoEvento.FOLHA, f"{folha.nome().capitalize()} paga",
            self.matricula)

    def _folha(self, competencia: Competencia,
               tipo: TipoFolha = TipoFolha.MENSAL) -> FolhaDePagamento:
        """A folha, ou CompetenciaInvalida se não foi gerada."""

        folha = self._empresa.folha_de(competencia, tipo)
        if folha is None:
            raise CompetenciaInvalida(
                f"A folha de {competencia} ({tipo.value.lower()}) ainda "
                f"não foi gerada.")
        return folha

    # ---------------- horas extras ----------------
    def pagar_horas_extras(self, funcionario: Funcionario,
                           horas: timedelta,
                           competencia: Competencia | None = None,
                           hoje: date | None = None) -> PagamentoDeHoras:
        """Transforma horas do banco em pagamento, na folha do mês.

        A folha do mês ainda precisa ser rascunho (ou nem existir): uma
        folha aprovada não muda mais.
        """

        self._empresa.conferir_funcionario(funcionario)
        hoje = hoje or date.today()
        competencia = competencia or Competencia.de_data(hoje)
        folha = self._empresa.folha_de(competencia)
        if folha is not None:
            folha.conferir_rascunho()
        pagamento = PagamentoDeHoras(competencia,
                                     int(horas.total_seconds() // 60),
                                     hoje, self.matricula)
        funcionario._pagar_horas(pagamento)
        return pagamento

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
