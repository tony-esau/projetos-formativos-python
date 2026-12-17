"""A classe Setor, que agrupa funcionários sob um gestor."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rh.excecoes import FuncionarioNaoEncontrado

# Os tipos abaixo só são importados quando um verificador de tipos lê o
# código, e não quando o programa roda. Isso evita importação circular:
# o Funcionario também vai importar o Setor.
if TYPE_CHECKING:
    from rh.pessoas.funcionario import Funcionario
    from rh.pessoas.gestor import Gestor


class Setor:
    """Um setor da empresa, como 'Financeiro', com os seus funcionários."""

    def __init__(self, nome: str):
        """Cria o setor vazio e ainda sem gestor."""

        self.nome = nome.strip()
        self.gestor: Gestor | None = None
        self._funcionarios: list[Funcionario] = []

    def adicionar(self, funcionario: Funcionario):
        """Coloca o funcionário no setor. Se ele já está, nada muda."""

        if funcionario not in self._funcionarios:
            self._funcionarios.append(funcionario)

    def remover(self, funcionario: Funcionario):
        """Tira o funcionário do setor."""

        if funcionario not in self._funcionarios:
            raise FuncionarioNaoEncontrado(
                f"{funcionario} não está no setor {self.nome}")
        self._funcionarios.remove(funcionario)

    def funcionarios(self) -> list[Funcionario]:
        """Devolve uma cópia da lista de funcionários do setor.

        É uma cópia de propósito: quem receber a lista pode mexer nela à
        vontade sem mudar o setor. Para mudar, só por adicionar e remover.
        """

        return list(self._funcionarios)

    def __len__(self) -> int:
        """Número de funcionários: len(setor)."""

        return len(self._funcionarios)

    def __contains__(self, funcionario: Funcionario) -> bool:
        """Permite perguntar se alguém está no setor: ana in setor."""

        return funcionario in self._funcionarios

    def __str__(self) -> str:
        """'Financeiro (3 funcionários)'."""

        return f"{self.nome} ({len(self)} funcionário(s))"

    def __repr__(self) -> str:
        """Texto para o programador, mostrado nos testes."""

        return f"Setor({self.nome!r})"
