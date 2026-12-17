"""A classe Empresa: o cadastro central de funcionários, setores e cargos."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from rh.excecoes import (CargoNaoEncontrado, CpfDuplicado,
                         FuncionarioNaoEncontrado, MatriculaDuplicada,
                         NomeDuplicado, SetorNaoEncontrado)
from rh.folha.folha_pagamento import StatusFolha
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.validacao import validar_cpf

if TYPE_CHECKING:
    from rh.folha.competencia import Competencia
    from rh.folha.folha_pagamento import FolhaDePagamento
    from rh.folha.holerite import Holerite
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
        # As folhas de pagamento, uma por competência.
        self._folhas: dict[Competencia, FolhaDePagamento] = {}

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

    # ---------------- folhas de pagamento ----------------
    def guardar_folha(self, folha: FolhaDePagamento):
        """Guarda a folha do mês, no lugar de um rascunho anterior.

        Uma folha já aprovada do mesmo mês não pode ser substituída.
        """

        anterior = self._folhas.get(folha.competencia)
        if anterior is not None:
            anterior.conferir_rascunho()
        self._folhas[folha.competencia] = folha

    def folha_de(self, competencia: Competencia) -> FolhaDePagamento | None:
        """A folha do mês, ou None se ainda não foi gerada."""

        return self._folhas.get(competencia)

    def folhas(self) -> list[FolhaDePagamento]:
        """Todas as folhas, da mais antiga para a mais nova."""

        return [self._folhas[c] for c in sorted(self._folhas)]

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
