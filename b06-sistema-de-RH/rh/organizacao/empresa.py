"""A classe Empresa: o cadastro central de funcionários, setores e cargos."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from rh.excecoes import (CargoNaoEncontrado, CpfDuplicado,
                         FuncionarioNaoEncontrado, MatriculaDuplicada,
                         NomeDuplicado, SetorNaoEncontrado,
                         VagaNaoEncontrada)
from rh.folha.folha_pagamento import StatusFolha
from rh.folha.tipo_folha import TipoFolha
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.solicitacao import StatusSolicitacao
from rh.texto import normalizar
from rh.validacao import validar_cpf

if TYPE_CHECKING:
    from rh.folha.competencia import Competencia
    from rh.folha.folha_pagamento import FolhaDePagamento
    from rh.folha.holerite import Holerite
    from rh.folha.reajuste import SolicitacaoReajuste
    from rh.pessoas.candidato import Candidato
    from rh.recrutamento.vaga import StatusVaga, Vaga
    from rh.organizacao.cargo import Cargo
    from rh.organizacao.setor import Setor
    from rh.pessoas.funcionario import Funcionario


class Empresa:
    """Guarda e busca todos os funcionários, setores e cargos.

    Os funcionários ficam num dicionário indexado pela matrícula, e os
    setores e cargos em dicionários indexados pelo nome. Buscar num
    dicionário pela chave é direto, sem percorrer a lista inteira.
    """

    def __init__(self, nome: str):
        """Cria uma empresa vazia."""

        self.nome = nome.strip()
        self._funcionarios: dict[int, Funcionario] = {}
        self._setores: dict[str, Setor] = {}
        self._cargos: dict[str, Cargo] = {}
        # O registro das mudanças que não são de uma pessoa só: setores,
        # cargos, faixas salariais e gestores.
        self._registro: list[EventoHistorico] = []
        # As folhas de pagamento, uma por competência e tipo: a chave
        # é uma tupla, (11/2026, MENSAL) e (11/2026, 13º 1ª parcela).
        self._folhas: dict[tuple[Competencia, TipoFolha],
                           FolhaDePagamento] = {}
        self._reajustes: list[SolicitacaoReajuste] = []
        # O recrutamento: as vagas pelo código e os candidatos de fora
        # pelo CPF.
        self._vagas: dict[int, Vaga] = {}
        self._candidatos: dict[str, Candidato] = {}

    @staticmethod
    def _chave(nome: str) -> str:
        """A chave de busca de um nome: sem espaços nas pontas e sem
        diferença entre maiúsculas e minúsculas ('TI' e 'ti' são iguais).
        """

        return nome.strip().casefold()

    # ---------------- setores ----------------
    def adicionar_setor(self, setor: Setor):
        """Cadastra um setor. O nome não pode se repetir."""

        chave = self._chave(setor.nome)
        if chave in self._setores:
            raise NomeDuplicado(f"Já existe um setor chamado {setor.nome}")
        self._setores[chave] = setor

    def buscar_setor(self, nome: str) -> Setor:
        """O setor com esse nome, ou SetorNaoEncontrado."""

        try:
            return self._setores[self._chave(nome)]
        except KeyError:
            # 'from None' esconde o KeyError, que é um detalhe interno.
            raise SetorNaoEncontrado(
                f"Não existe setor chamado {nome}") from None

    def conferir_setor(self, setor: Setor):
        """Levanta SetorNaoEncontrado se o setor não é desta empresa."""

        # 'is not' compara a identidade: precisa ser o MESMO objeto
        # cadastrado, e não só um setor com o mesmo nome.
        if self._setores.get(self._chave(setor.nome)) is not setor:
            raise SetorNaoEncontrado(
                f"O setor {setor.nome} não é desta empresa")

    def setores(self) -> list[Setor]:
        """Uma lista com todos os setores, em ordem de nome."""

        return sorted(self._setores.values(), key=lambda s: s.nome)

    # ---------------- cargos ----------------
    def adicionar_cargo(self, cargo: Cargo):
        """Cadastra um cargo. O nome não pode se repetir."""

        chave = self._chave(cargo.nome)
        if chave in self._cargos:
            raise NomeDuplicado(f"Já existe um cargo chamado {cargo.nome}")
        self._cargos[chave] = cargo

    def buscar_cargo(self, nome: str) -> Cargo:
        """O cargo com esse nome, ou CargoNaoEncontrado."""

        try:
            return self._cargos[self._chave(nome)]
        except KeyError:
            raise CargoNaoEncontrado(
                f"Não existe cargo chamado {nome}") from None

    def conferir_cargo(self, cargo: Cargo):
        """Levanta CargoNaoEncontrado se o cargo não é desta empresa."""

        # 'is not' compara a identidade: precisa ser o MESMO objeto
        # cadastrado, e não só um cargo com o mesmo nome.
        if self._cargos.get(self._chave(cargo.nome)) is not cargo:
            raise CargoNaoEncontrado(
                f"O cargo {cargo.nome} não é desta empresa")

    def cargos(self) -> list[Cargo]:
        """Uma lista com todos os cargos, em ordem de nome."""

        return sorted(self._cargos.values(), key=lambda c: c.nome)

    # ---------------- funcionários ----------------
    def proxima_matricula(self) -> int:
        """A matrícula livre seguinte: a maior que existe mais um."""

        return max(self._funcionarios, default=0) + 1

    def cpf_em_uso(self, cpf: str) -> bool:
        """True se algum funcionário ATIVO já tem esse CPF.

        Desligados não contam, para que um ex-funcionário possa ser
        readmitido.
        """

        cpf = validar_cpf(cpf)
        return any(f.cpf == cpf for f in self.funcionarios_ativos())

    def adicionar_funcionario(self, funcionario: Funcionario):
        """Cadastra um funcionário, conferindo tudo antes de guardar.

        A matrícula e o CPF não podem se repetir, e o setor e o cargo
        precisam estar cadastrados nesta empresa.
        """

        if funcionario.matricula in self._funcionarios:
            raise MatriculaDuplicada(
                f"A matrícula {funcionario.matricula} já está em uso")
        if self.cpf_em_uso(funcionario.cpf):
            raise CpfDuplicado(
                f"Já existe um funcionário ativo com o CPF de "
                f"{funcionario.nome}")
        self.conferir_setor(funcionario.setor)
        self.conferir_cargo(funcionario.cargo)
        self._funcionarios[funcionario.matricula] = funcionario

    def conferir_funcionario(self, funcionario: Funcionario):
        """Levanta FuncionarioNaoEncontrado se ele não é desta empresa."""

        if self._funcionarios.get(funcionario.matricula) is not funcionario:
            raise FuncionarioNaoEncontrado(
                f"{funcionario.nome} não está cadastrado(a) nesta empresa")

    def buscar_por_matricula(self, matricula: int) -> Funcionario:
        """O funcionário com essa matrícula, ou FuncionarioNaoEncontrado."""

        try:
            return self._funcionarios[matricula]
        except KeyError:
            raise FuncionarioNaoEncontrado(
                f"Nenhum funcionário tem a matrícula {matricula}") from None

    def buscar_por_cpf(self, cpf: str) -> Funcionario:
        """O funcionário com esse CPF, de preferência o ativo.

        Aceita o CPF com ou sem pontuação. Se a pessoa foi desligada e
        readmitida, devolve o cadastro ativo.
        """

        cpf = validar_cpf(cpf)
        encontrados = [f for f in self._funcionarios.values()
                       if f.cpf == cpf]
        if not encontrados:
            raise FuncionarioNaoEncontrado("Nenhum funcionário tem esse CPF")
        ativos = [f for f in encontrados if f.ativo]
        return (ativos or encontrados)[-1]

    def funcionarios(self) -> list[Funcionario]:
        """Todos os funcionários, ativos e desligados, por matrícula."""

        return [self._funcionarios[m] for m in sorted(self._funcionarios)]

    def buscar_por_nome(self, trecho: str,
                        so_ativos: bool = True) -> list[Funcionario]:
        """Quem tem o trecho no nome, sem ligar para acento nem para
        maiúscula: 'jose' acha 'José Ávila'."""

        trecho = normalizar(trecho)
        if not trecho:
            return []
        pessoas = self.funcionarios_ativos() if so_ativos \
            else self.funcionarios()
        return [f for f in pessoas if trecho in normalizar(f.nome)]

    def funcionarios_ativos(self) -> list[Funcionario]:
        """Só os funcionários ativos, por matrícula."""

        return [f for f in self.funcionarios() if f.ativo]

    def _substituir(self, antigo: Funcionario, novo: Funcionario):
        """Troca o objeto de um funcionário por outro, na mesma matrícula.

        Usado na promoção: o Gestor criado a partir do Funcionario toma
        o lugar dele no cadastro.
        """

        self.conferir_funcionario(antigo)
        if novo.matricula != antigo.matricula:
            raise ValueError("O substituto precisa ter a mesma matrícula")
        self._funcionarios[novo.matricula] = novo
        # As candidaturas internas passam a apontar para o objeto novo:
        # a pessoa é a mesma.
        for vaga in self._vagas.values():
            for candidatura in vaga.candidaturas():
                if candidatura.candidato is antigo:
                    candidatura._candidato = novo

    # ---------------- folhas de pagamento ----------------
    def guardar_folha(self, folha: FolhaDePagamento):
        """Guarda a folha do mês, no lugar de um rascunho anterior.

        Uma folha já aprovada do mesmo mês não pode ser substituída.
        """

        chave = (folha.competencia, folha.tipo)
        anterior = self._folhas.get(chave)
        if anterior is not None:
            anterior.conferir_rascunho()
        self._folhas[chave] = folha

    def folha_de(self, competencia: Competencia,
                 tipo: TipoFolha = TipoFolha.MENSAL
                 ) -> FolhaDePagamento | None:
        """A folha do mês (e do tipo), ou None se ainda não foi gerada."""

        return self._folhas.get((competencia, tipo))

    def folhas(self, tipo: TipoFolha | None = None
               ) -> list[FolhaDePagamento]:
        """As folhas, da mais antiga para a mais nova; só as de um tipo,
        se pedido. No mesmo mês, a mensal vem antes do 13º."""

        ordem = list(TipoFolha)
        chaves = sorted(self._folhas,
                        key=lambda c: (c[0], ordem.index(c[1])))
        return [self._folhas[c] for c in chaves
                if tipo is None or c[1] is tipo]

    def holerites_de(self, matricula: int,
                     so_aprovados: bool = True) -> list[Holerite]:
        """Os holerites de uma pessoa, do mais antigo ao mais novo.

        Por padrão, só os de folhas aprovadas ou pagas: um rascunho
        ainda pode mudar, e a pessoa não deve vê-lo.
        """

        holerites = []
        for folha in self.folhas():
            if so_aprovados and folha.status is StatusFolha.RASCUNHO:
                continue
            holerite = folha.holerite_de(matricula)
            if holerite is not None:
                holerites.append(holerite)
        return holerites

    # ---------------- pedidos de reajuste ----------------
    def adicionar_reajuste(self, pedido: SolicitacaoReajuste):
        """Guarda um pedido de reajuste."""

        self._reajustes.append(pedido)

    def reajustes(self) -> list[SolicitacaoReajuste]:
        """Todos os pedidos, do mais antigo ao mais novo."""

        return list(self._reajustes)

    def reajustes_pendentes(self) -> list[SolicitacaoReajuste]:
        """Os pedidos que esperam a gerência."""

        return [r for r in self._reajustes
                if r.status is StatusSolicitacao.PENDENTE]

    # ---------------- vagas e candidatos ----------------
    def proximo_codigo_de_vaga(self) -> int:
        """O código livre seguinte."""

        return max(self._vagas, default=0) + 1

    def adicionar_vaga(self, vaga: Vaga):
        """Guarda uma vaga. O cargo e o setor precisam ser daqui."""

        if vaga.codigo in self._vagas:
            raise ValueError(f"Já existe a vaga {vaga.codigo}")
        self.conferir_cargo(vaga.cargo)
        self.conferir_setor(vaga.setor)
        self._vagas[vaga.codigo] = vaga

    def vagas(self, status: StatusVaga | None = None) -> list[Vaga]:
        """As vagas pelo código; só as de um status, se pedido."""

        return [self._vagas[c] for c in sorted(self._vagas)
                if status is None or self._vagas[c].status is status]

    def buscar_vaga(self, codigo: int) -> Vaga:
        """A vaga com esse código, ou VagaNaoEncontrada."""

        try:
            return self._vagas[codigo]
        except KeyError:
            raise VagaNaoEncontrada(
                f"Nenhuma vaga tem o código {codigo}") from None

    def adicionar_candidato(self, candidato: Candidato):
        """Guarda um candidato de fora. O CPF não pode se repetir."""

        if candidato.cpf in self._candidatos:
            raise CpfDuplicado(
                f"Já há um candidato com o CPF de {candidato.nome}")
        self._candidatos[candidato.cpf] = candidato

    def candidatos(self) -> list[Candidato]:
        """Os candidatos de fora, pela ordem do nome."""

        return sorted(self._candidatos.values(), key=lambda c: c.nome)

    def buscar_candidato(self, cpf: str) -> Candidato | None:
        """O candidato com esse CPF, ou None."""

        return self._candidatos.get(validar_cpf(cpf))

    # ---------------- registro de mudanças ----------------
    def registrar_evento(self, tipo: TipoEvento, descricao: str,
                         por: int | None = None):
        """Acrescenta uma mudança ao registro da empresa."""

        self._registro.append(EventoHistorico(date.today(), tipo,
                                              descricao, registrado_por=por))

    def registro(self) -> list[EventoHistorico]:
        """Uma cópia do registro, da mudança mais antiga à mais nova."""

        return list(self._registro)

    def _restaurar_registro(self, eventos: list[EventoHistorico]):
        """Devolve o registro gravado num arquivo. Só o armazenamento usa.
        """

        self._registro = list(eventos)

    # ---------------- métodos especiais ----------------
    def __len__(self) -> int:
        """len(empresa): quantos funcionários ATIVOS ela tem."""

        return len(self.funcionarios_ativos())

    def __str__(self) -> str:
        """'Padaria Bom Pão (12 funcionário(s) ativo(s))'."""

        return f"{self.nome} ({len(self)} funcionário(s) ativo(s))"

    def __repr__(self) -> str:
        """Empresa(nome='Padaria Bom Pão')."""

        return f"Empresa(nome={self.nome!r})"
