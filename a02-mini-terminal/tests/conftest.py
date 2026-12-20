"""Fixtures compartilhadas pelos testes."""

from pathlib import Path

import pytest

from minishell.sessao import Sessao
from minishell.shell import Shell


@pytest.fixture
def area(tmp_path: Path) -> Path:
    """Monta uma pasta de trabalho com arquivos e subpastas de teste.

    Inclui um nome com espaço e um com acento, para testar aspas e
    codificação.
    """
    pasta = tmp_path / "area"
    (pasta / "projetos" / "a01").mkdir(parents=True)
    (pasta / "fotos").mkdir()
    (pasta / "projetos" / "a01" / "notas.txt").write_text(
        "primeira nota\n", encoding="utf-8"
    )
    (pasta / "projetos" / "meu arquivo.txt").write_text(
        "linha 1\nlinha 2\n", encoding="utf-8"
    )
    (pasta / "fotos" / "Praia.JPG").write_bytes(b"foto")
    (pasta / "relatório.md").write_text("# Relatório\n", encoding="utf-8")
    return pasta


@pytest.fixture
def sessao(tmp_path: Path, area: Path) -> Sessao:
    """Sessão que começa na área de teste e guarda os dados à parte."""
    return Sessao(
        pasta_atual=area,
        inicio=area,
        pasta_dados=tmp_path / "dados",
    )


@pytest.fixture
def shell(sessao: Sessao) -> Shell:
    """Terminal ligado à sessão de teste."""
    return Shell(sessao)
