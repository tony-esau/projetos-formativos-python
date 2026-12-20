"""Decorador @comando e o dicionário com todos os comandos internos.

Para criar um comando novo, basta escrever uma função que recebe a
sessão e a lista de argumentos e marcá-la com o decorador:

    @comando("onde")
    def onde(sessao, args):
        \"\"\"Mostra a pasta atual.\"\"\"
        print(sessao.pasta_atual)

O laço principal do shell só consulta o dicionário COMANDOS, então não
precisa ser alterado quando um comando novo é criado. A docstring da
função vira o texto do comando "ajuda".
"""

import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

# Assinatura das funções de comando: (sessao, args) -> None. A sessão é
# anotada como Any para evitar uma importação circular com sessao.py.
FuncaoComando = Callable[[Any, list[str]], None]


class ErroComando(Exception):
    """Erro esperado em um comando; a mensagem é mostrada ao usuário."""


class SairDoShell(Exception):
    """Sinaliza que o usuário pediu para encerrar o terminal."""


@dataclass(frozen=True)
class Comando:
    """Um comando interno: nome principal, outros nomes e a função."""

    nome: str
    outros_nomes: tuple[str, ...]
    funcao: FuncaoComando

    @property
    def ajuda(self) -> str:
        """Texto completo da ajuda, tirado da docstring da função."""
        return inspect.getdoc(self.funcao) or "Sem descrição."

    @property
    def resumo(self) -> str:
        """Primeira linha da ajuda, usada na lista de comandos."""
        return self.ajuda.splitlines()[0]


COMANDOS: dict[str, Comando] = {}


def comando(
    nome: str, *outros_nomes: str
) -> Callable[[FuncaoComando], FuncaoComando]:
    """Decorador que registra a função como um comando interno.

    O mesmo comando pode ter outros nomes, como a versão com acento:
    @comando("arvore", "árvore").
    """

    def registrar(funcao: FuncaoComando) -> FuncaoComando:
        """Coloca o comando no dicionário com cada um dos seus nomes."""
        novo = Comando(nome, outros_nomes, funcao)
        for cada_nome in (nome, *outros_nomes):
            if cada_nome in COMANDOS:
                raise ValueError(f'O comando "{cada_nome}" já existe.')
            COMANDOS[cada_nome] = novo
        return funcao

    return registrar


def buscar_comando(nome: str) -> Comando | None:
    """Devolve o comando com esse nome, ou None se ele não existir."""
    return COMANDOS.get(nome)


def listar_comandos() -> list[Comando]:
    """Devolve cada comando uma única vez, em ordem alfabética."""
    unicos = {comando_.nome: comando_ for comando_ in COMANDOS.values()}
    return [unicos[nome] for nome in sorted(unicos)]
