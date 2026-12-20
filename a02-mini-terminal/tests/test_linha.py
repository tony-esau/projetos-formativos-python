"""Testes da análise da linha: &&, redirecionamento e apelidos."""

import pytest

from minishell.linha import (
    expandir_apelido,
    separar_encadeamento,
    separar_redirecionamento,
)
from minishell.registro import ErroComando


@pytest.mark.parametrize(
    ("linha", "esperado"),
    [
        ("onde", ["onde"]),
        ("criarpasta x && ir x", ["criarpasta x", "ir x"]),
        ("a && b && c", ["a", "b", "c"]),
        ('procurar "a && b"', ['procurar "a && b"']),
        ("echo a & b", ["echo a & b"]),
    ],
)
def test_separar_encadeamento(linha: str, esperado: list[str]) -> None:
    """Só os && fora das aspas separam comandos."""
    assert separar_encadeamento(linha) == esperado


@pytest.mark.parametrize("linha", ["&& onde", "onde &&", "a && && b"])
def test_encadeamento_incompleto(linha: str) -> None:
    """&& sem comando de um dos lados gera erro."""
    with pytest.raises(ErroComando, match="Falta um comando"):
        separar_encadeamento(linha)


@pytest.mark.parametrize(
    ("segmento", "esperado"),
    [
        ("listar", ("listar", None, "w")),
        ("listar > lista.txt", ("listar", "lista.txt", "w")),
        ("listar>>lista.txt", ("listar", "lista.txt", "a")),
        ('listar > "minha lista.txt"', ("listar", "minha lista.txt", "w")),
        ('procurar "a > b"', ('procurar "a > b"', None, "w")),
    ],
)
def test_separar_redirecionamento(segmento: str, esperado: tuple) -> None:
    """> substitui, >> acrescenta e > entre aspas não conta."""
    assert separar_redirecionamento(segmento) == esperado


@pytest.mark.parametrize(
    "segmento", ["listar >", "listar > a.txt b.txt", "> a.txt"]
)
def test_redirecionamento_invalido(segmento: str) -> None:
    """Falta de arquivo, arquivos a mais ou falta de comando geram erro."""
    with pytest.raises(ErroComando):
        separar_redirecionamento(segmento)


def test_expandir_apelido() -> None:
    """Só a primeira palavra, e só se for o nome inteiro, é trocada."""
    apelidos = {"testar": "pytest -q", "ls": "listar -d"}
    assert expandir_apelido("testar -x", apelidos) == "pytest -q -x"
    assert expandir_apelido("ls", apelidos) == "listar -d"
    assert expandir_apelido("testar.exe", apelidos) == "testar.exe"
    assert expandir_apelido("ler testar", apelidos) == "ler testar"
