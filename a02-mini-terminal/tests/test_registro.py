"""Testes do decorador @comando e do dicionário de comandos."""

import pytest

from minishell import registro
from minishell.registro import buscar_comando, comando, listar_comandos


@pytest.fixture(autouse=True)
def registro_vazio(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cada teste usa um dicionário de comandos vazio e só seu."""
    monkeypatch.setattr(registro, "COMANDOS", {})


def test_decorador_registra_todos_os_nomes() -> None:
    """O comando fica disponível pelo nome e pelos outros nomes."""

    @comando("arvore", "árvore")
    def exemplo(sessao, args):
        """Explica o exemplo.

        Mais detalhes.
        """

    assert buscar_comando("arvore") is buscar_comando("árvore")
    assert buscar_comando("arvore").funcao is exemplo
    assert buscar_comando("arvore").resumo == "Explica o exemplo."
    assert "Mais detalhes." in buscar_comando("arvore").ajuda


def test_nome_repetido_gera_erro() -> None:
    """Dois comandos com o mesmo nome não podem existir."""

    @comando("teste")
    def primeiro(sessao, args):
        """Primeiro."""

    with pytest.raises(ValueError, match="já existe"):

        @comando("teste")
        def segundo(sessao, args):
            """Segundo."""


def test_comando_sem_docstring() -> None:
    """Sem docstring, a ajuda avisa que não há descrição."""

    @comando("mudo")
    def mudo(sessao, args):
        pass

    assert buscar_comando("mudo").resumo == "Sem descrição."


def test_listar_cada_comando_uma_vez() -> None:
    """Outros nomes não duplicam o comando na lista."""

    @comando("b", "bê")
    def b(sessao, args):
        """B."""

    @comando("a")
    def a(sessao, args):
        """A."""

    assert [c.nome for c in listar_comandos()] == ["a", "b"]


def test_comando_inexistente() -> None:
    """Um nome que não foi registrado devolve None."""
    assert buscar_comando("nada") is None
