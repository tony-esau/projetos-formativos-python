"""A classe GerenteRH: o analista de RH que também decide."""

from __future__ import annotations

from decimal import Decimal

from rh.dinheiro import centavos
from rh.excecoes import (PapelInvalido, ReajusteInvalido,
                         SalarioForaDaFaixa, TabelaFiscalNaoEncontrada)
from rh.ferias.solicitacao_ferias import SolicitacaoFerias
from rh.folha.competencia import Competencia
from rh.folha.reajuste import SolicitacaoReajuste
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VinculoCLT
from rh.formatacao import formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor
from rh.pessoas.lider import Lider
from rh.solicitacao import StatusSolicitacao


class GerenteRH(AnalistaRH, Lider):
    """Faz tudo o que o AnalistaRH faz e mais as decisões de gerência.

    Como herda de AnalistaRH, que herda de Funcionario, um GerenteRH
    também é um AnalistaRH, um Funcionario e uma Pessoa.
    """

    def papel(self) -> str:
        """Sobrescreve o papel() do AnalistaRH."""

        return "Gerente de RH"

    def promover_a_gestor(self, funcionario: Funcionario,
                          setor: Setor) -> Gestor:
        """Promove um funcionário comum a gestor do setor.

        Devolve o novo objeto Gestor; o objeto antigo deixa de valer.
        """

        # type() pega a classe exata. isinstance() aceitaria também um
        # AnalistaRH, que perderia o papel de RH ao virar Gestor.
        if type(funcionario) is not Funcionario:
            raise PapelInvalido(f"{funcionario} não é um funcionário comum")
        self._empresa.conferir_funcionario(funcionario)
        self._empresa.conferir_setor(setor)

        anterior = setor.gestor
        gestor = Gestor.a_partir_de(funcionario)
        self._empresa._substituir(funcionario, gestor)
        gestor._assumir(setor)
        gestor._registrar_evento(TipoEvento.PROMOCAO,
                                 f"Promoção a gestor(a) do setor "
                                 f"{setor.nome}", por=self.matricula)
        self._registrar_gestao(setor, gestor, anterior, "promoção")
        return gestor

    def promover_a_analista_rh(self, funcionario: Funcionario
                               ) -> AnalistaRH:
        """Promove um funcionário comum a analista de RH.

        A pessoa continua no cargo e no setor dela; ganha o papel de RH
        (admitir, gerar a folha, conduzir seleções...). A mudança de
        cargo, se houver, segue pelo pedido de reajuste.
        """

        if type(funcionario) is not Funcionario:
            raise PapelInvalido(f"{funcionario} não é um funcionário comum")
        self._empresa.conferir_funcionario(funcionario)
        analista = AnalistaRH.a_partir_de(funcionario, self._empresa)
        self._empresa._substituir(funcionario, analista)
        analista._registrar_evento(TipoEvento.PROMOCAO,
                                   "Passou a ser analista de RH",
                                   por=self.matricula)
        self._empresa.registrar_evento(
            TipoEvento.PROMOCAO,
            f"{analista.nome} passou a ser analista de RH", self.matricula)
        return analista

    def definir_gestor(self, setor: Setor, gestor: Gestor):
        """Põe um gestor já existente à frente de um setor."""

        if not isinstance(gestor, Gestor):
            raise PapelInvalido(f"{gestor} não é gestor(a)")
        self._empresa.conferir_funcionario(gestor)
        self._empresa.conferir_setor(setor)
        anterior = setor.gestor
        gestor._assumir(setor)
        self._registrar_gestao(setor, gestor, anterior, "definição")

    def _registrar_gestao(self, setor: Setor, gestor: Gestor,
                          anterior: Gestor | None, motivo: str):
        """Registra na empresa quem passou a gerenciar o setor."""

        troca = f", no lugar de {anterior.nome}" if anterior else ""
        self._empresa.registrar_evento(
            TipoEvento.GESTAO_DE_SETOR,
            f"{gestor.nome} passou a gerenciar o setor {setor.nome}"
            f"{troca} ({motivo})", self.matricula)

    # ---------------- folha de pagamento ----------------
    def aprovar_folha(self, competencia: Competencia,
                      tipo: TipoFolha = TipoFolha.MENSAL):
        """Aprova a folha. Quem gerou não pode aprovar.

        É a segregação de funções: a mesma pessoa não deve fazer e
        conferir o próprio trabalho, ainda mais quando há dinheiro.
        Folha provisória (com tabelas de outro ano) também não passa.
        """

        folha = self._folha(competencia, tipo)
        if folha.gerada_por == self.matricula:
            raise PapelInvalido("Quem gerou a folha não pode aprová-la.")
        if folha.provisoria:
            raise TabelaFiscalNaoEncontrada(
                f"A {folha.nome()} usou as tabelas de {folha.tabela_ano}. "
                f"Crie as de {competencia.ano} e gere a folha de novo.")
        folha.aprovar(self.matricula)
        self._empresa.registrar_evento(
            TipoEvento.FOLHA, f"{folha.nome().capitalize()} aprovada",
            self.matricula)

    # ---------------- reajustes ----------------
    def aprovar_reajuste(self, pedido: SolicitacaoReajuste):
        """Aprova o pedido e aplica o novo salário (e o novo cargo).

        Confere tudo de novo antes: entre o pedido e a aprovação, a
        faixa do cargo ou a situação da pessoa podem ter mudado.
        """

        self._conferir_pedido(pedido)
        funcionario = self._empresa.buscar_por_matricula(pedido.matricula)
        funcionario._conferir_ativo()
        cargo = pedido.novo_cargo or funcionario.cargo
        if not cargo.aceita_salario(pedido.novo_salario):
            raise SalarioForaDaFaixa(
                f"{formatar_moeda(pedido.novo_salario)} está fora da faixa "
                f"de {cargo}")
        if cargo is not funcionario.cargo:
            funcionario._mudar_cargo(cargo, pedido.novo_salario,
                                     por=self.matricula)
        else:
            funcionario._reajustar(pedido.novo_salario, por=self.matricula)
        pedido.aprovar(self.matricula)
        self._empresa.registrar_evento(TipoEvento.REAJUSTE_SOLICITADO,
                                       f"Reajuste aprovado: {pedido}",
                                       self.matricula)

    def recusar_reajuste(self, pedido: SolicitacaoReajuste, motivo: str):
        """Recusa o pedido, com o motivo."""

        self._conferir_pedido(pedido)
        pedido.recusar(motivo, self.matricula)
        self._empresa.registrar_evento(TipoEvento.REAJUSTE_SOLICITADO,
                                       f"Reajuste recusado: {pedido}",
                                       self.matricula)

    def _conferir_pedido(self, pedido: SolicitacaoReajuste):
        """O pedido é desta empresa e não foi feito por quem decide."""

        if pedido not in self._empresa.reajustes():
            raise ReajusteInvalido("Este pedido não é desta empresa.")
        if pedido.solicitado_por == self.matricula:
            raise PapelInvalido("Quem pediu o reajuste não pode decidi-lo.")

    def aplicar_reajuste_coletivo(self, percentual: Decimal,
                                  justificativa: str) -> int:
        """Reajusta todos os ativos CLT pelo mesmo percentual (dissídio).

        Confere todos antes de mudar qualquer um: se algum salário novo
        sair da faixa do cargo, nada muda, e a mensagem diz quem. A
        saída é atualizar as faixas antes do reajuste.
        Devolve quantas pessoas foram reajustadas.
        """

        percentual = Decimal(percentual)
        if percentual <= 0:
            raise ReajusteInvalido("O percentual precisa ser positivo.")
        if not justificativa or not justificativa.strip():
            raise ReajusteInvalido("Informe a justificativa.")
        fator = 1 + percentual / 100
        novos = [(f, centavos(f.salario * fator))
                 for f in self._empresa.funcionarios_ativos()
                 if isinstance(f.vinculo, VinculoCLT)]
        fora = [f.nome for f, salario in novos
                if not f.cargo.aceita_salario(salario)]
        if fora:
            raise SalarioForaDaFaixa(
                f"Ficariam fora da faixa do cargo: {', '.join(fora)}. "
                f"Atualize as faixas antes.")
        for funcionario, salario in novos:
            funcionario._reajustar(salario, por=self.matricula)
        self._empresa.registrar_evento(
            TipoEvento.REAJUSTE_COLETIVO,
            f"Reajuste coletivo de {percentual}% para {len(novos)} "
            f"funcionário(s): {justificativa.strip()}", self.matricula)
        return len(novos)

    # ---------------- férias de quem não tem gestor ----------------
    def ferias_pendentes(self) -> list[tuple[Funcionario,
                                             SolicitacaoFerias]]:
        """Pedidos pendentes que cabem ao gerente de RH decidir.

        São os de quem está num setor sem gestor, e os do próprio
        gestor do setor. Tem o mesmo nome do método do Gestor: a
        interface chama ferias_pendentes() sem saber quem é quem.
        """

        return [(f, s) for f in self._empresa.funcionarios_ativos()
                if self._cabe_a_mim(f)
                for s in f.solicitacoes_ferias()
                if s.status is StatusSolicitacao.PENDENTE]

    def aprovar_ferias(self, funcionario: Funcionario,
                       solicitacao: SolicitacaoFerias):
        """Aprova as férias de quem não tem gestor acima."""

        self._conferir_quem_decide(funcionario)
        funcionario._decidir_ferias(solicitacao, True, por=self.matricula)

    def recusar_ferias(self, funcionario: Funcionario,
                       solicitacao: SolicitacaoFerias, motivo: str):
        """Recusa as férias de quem não tem gestor acima."""

        self._conferir_quem_decide(funcionario)
        funcionario._decidir_ferias(solicitacao, False, motivo,
                                    por=self.matricula)

    # ---------------- desempenho de quem não tem gestor ----------------
    def liderados(self) -> list[Funcionario]:
        """Para o Lider: quem não tem gestor acima, e os gestores."""

        return [f for f in self._empresa.funcionarios_ativos()
                if self._cabe_a_mim(f)]

    def _conferir_liderado(self, funcionario: Funcionario):
        """Para o Lider: a mesma regra das férias."""

        self._empresa.conferir_funcionario(funcionario)
        if funcionario is self:
            raise PapelInvalido("Ninguém avalia o próprio desempenho.")
        if not self._cabe_a_mim(funcionario):
            raise PapelInvalido(
                f"Quem cuida do desempenho de {funcionario.nome} é o "
                f"gestor do setor, {funcionario.setor.gestor.nome}.")

    def _cabe_a_mim(self, funcionario: Funcionario) -> bool:
        """True se as férias dessa pessoa são decididas pelo gerente."""

        gestor = funcionario.setor.gestor
        return funcionario is not self and gestor in (None, funcionario)

    def _conferir_quem_decide(self, funcionario: Funcionario):
        """Levanta PapelInvalido se não cabe ao gerente decidir."""

        self._empresa.conferir_funcionario(funcionario)
        if funcionario is self:
            raise PapelInvalido("Ninguém decide as próprias férias.")
        if not self._cabe_a_mim(funcionario):
            raise PapelInvalido(
                f"Quem decide as férias de {funcionario.nome} é o gestor "
                f"do setor, {funcionario.setor.gestor.nome}.")

    def definir_faixa_salarial(self, cargo: Cargo, minimo: Decimal,
                               maximo: Decimal):
        """Troca a faixa do cargo, se todos os salários atuais couberem.

        Confere tudo antes: se um funcionário ficasse fora da nova
        faixa, nada muda.
        """

        self._empresa.conferir_cargo(cargo)
        minimo, maximo = Cargo.conferir_faixa(minimo, maximo)
        for funcionario in self._empresa.funcionarios_ativos():
            if (funcionario.cargo is cargo
                    and not minimo <= funcionario.salario <= maximo):
                raise SalarioForaDaFaixa(
                    f"O salário de {funcionario.nome} "
                    f"({formatar_moeda(funcionario.salario)}) ficaria "
                    f"fora da nova faixa")
        antes = (f"{formatar_moeda(cargo.salario_minimo)} a "
                 f"{formatar_moeda(cargo.salario_maximo)}")
        cargo.definir_faixa(minimo, maximo)
        self._empresa.registrar_evento(
            TipoEvento.FAIXA_SALARIAL,
            f"Cargo {cargo.nome}: faixa de {antes} para "
            f"{formatar_moeda(minimo)} a {formatar_moeda(maximo)}",
            self.matricula)
