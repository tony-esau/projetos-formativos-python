"""A classe AnalistaRH: o funcionário que faz as rotinas do RH."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from rh.excecoes import CpfDuplicado
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.evento_historico import EventoHistorico
from rh.pessoas.funcionario import Funcionario

if TYPE_CHECKING:
    from rh.organizacao.empresa import Empresa


class AnalistaRH(Funcionario):
    """Um funcionário do RH: admite, desliga, transfere e reajusta.

    Ele é quem chama os métodos protegidos do Funcionario. Antes de
    mudar qualquer coisa, confere se o funcionário, o setor e o cargo
    são da empresa dele.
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
                email: str | None = None,
                telefone: str | None = None) -> Funcionario:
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
                                  telefone)
        self._empresa.adicionar_funcionario(funcionario)
        return funcionario

    def desligar(self, funcionario: Funcionario, data: date | None = None):
        """Desliga o funcionário. Os dados e o histórico continuam."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario._desligar(data)

    def redefinir_senha(self, funcionario: Funcionario):
        """Apaga a senha de quem esqueceu: no próximo acesso, a pessoa
        cria uma nova.
        """

        self._empresa.conferir_funcionario(funcionario)
        funcionario._conferir_ativo()
        funcionario._apagar_senha()

    # ---------------- mudanças ----------------
    def alterar_cargo(self, funcionario: Funcionario, cargo: Cargo,
                      salario: Decimal | None = None):
        """Troca o cargo e, se informado, o salário."""

        self._empresa.conferir_funcionario(funcionario)
        self._empresa.conferir_cargo(cargo)
        funcionario._mudar_cargo(cargo, salario)

    def transferir(self, funcionario: Funcionario, setor: Setor):
        """Muda o funcionário de setor."""

        self._empresa.conferir_funcionario(funcionario)
        self._empresa.conferir_setor(setor)
        funcionario._mudar_setor(setor)

    def reajustar_salario(self, funcionario: Funcionario, valor: Decimal):
        """Troca o salário, dentro da faixa do cargo."""

        self._empresa.conferir_funcionario(funcionario)
        funcionario.salario = valor

    # ---------------- cadastros ----------------
    def cadastrar_setor(self, nome: str) -> Setor:
        """Cria e cadastra um setor novo."""

        setor = Setor(nome)
        self._empresa.adicionar_setor(setor)
        return setor

    def cadastrar_cargo(self, nome: str, minimo: Decimal,
                        maximo: Decimal) -> Cargo:
        """Cria e cadastra um cargo novo."""

        cargo = Cargo(nome, minimo, maximo)
        self._empresa.adicionar_cargo(cargo)
        return cargo

    def consultar_historico(
            self, funcionario: Funcionario) -> list[EventoHistorico]:
        """O histórico completo de um funcionário da empresa."""

        self._empresa.conferir_funcionario(funcionario)
        return funcionario.historico()