"""Fixtures dos testes da interface."""

import pytest

from interface import tela


@pytest.fixture
def digitar(monkeypatch):
    """Troca o input() por respostas prontas, na ordem dada.

    Uso: digitar("1", "Ana", "") faz os próximos três input() devolverem
    "1", depois "Ana", depois "". As senhas, lidas com getpass, saem da
    mesma fila. Se o código pedir mais respostas do que as dadas, o
    teste falha com StopIteration.
    """

    def preparar(*respostas):
        """Guarda as respostas e instala o input() e o getpass falsos."""

        fila = iter(respostas)

        def responder(pergunta=""):
            """Devolve a próxima resposta da fila."""

            return next(fila)

        monkeypatch.setattr("builtins.input", responder)
        monkeypatch.setattr("getpass.getpass", responder)

    return preparar


@pytest.fixture(autouse=True)
def sem_limpar_tela(monkeypatch):
    """Nos testes, limpar a tela não faz nada (autouse: vale para todos).
    """

    monkeypatch.setattr(tela, "limpar", lambda: None)
