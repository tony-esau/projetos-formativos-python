"""Fixtures que valem para todos os testes."""

import pytest


@pytest.fixture(autouse=True)
def terminal_de_120_colunas(monkeypatch):
    """Todos os testes rodam como num terminal de 120 colunas.

    A largura das telas acompanha a janela; fixando a largura, a saída
    dos testes é a mesma em qualquer computador.
    """

    monkeypatch.setenv("COLUMNS", "120")
