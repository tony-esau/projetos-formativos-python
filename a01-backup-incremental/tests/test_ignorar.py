"""Testes da leitura do .backupignore e do filtro de arquivos."""

from pathlib import Path

import pytest

from backup.ignorar import casa_com_padrao, criar_filtro, ler_padroes


@pytest.mark.parametrize(
    ("caminho", "padrao", "esperado"),
    [
        ("rascunho.tmp", "*.tmp", True),
        ("pasta/sub/rascunho.tmp", "*.tmp", True),
        ("notas.txt", "*.tmp", False),
        (".venv/lib/site.py", ".venv/", True),
        ("projeto/.venv/lib/site.py", ".venv/", True),
        (".venv", ".venv/", False),
        ("a/__pycache__/x.pyc", "__pycache__/", True),
        ("docs/rascunhos/a.md", "docs/rascunhos/*", True),
        ("outro/docs/rascunhos/a.md", "docs/rascunhos/*", False),
        ("docs/final.md", "docs/rascunhos/*", False),
    ],
)
def test_casa_com_padrao(caminho: str, padrao: str, esperado: bool) -> None:
    """Cada tipo de padrão casa só com os caminhos que deve."""
    assert casa_com_padrao(caminho, padrao) is esperado


def test_ler_padroes_ignora_vazias_e_comentarios(tmp_path: Path) -> None:
    """Linhas vazias e comentários não viram padrões."""
    (tmp_path / ".backupignore").write_text(
        "# arquivos temporários\n*.tmp\n\n  .venv/  \n", encoding="utf-8"
    )
    assert ler_padroes(tmp_path) == ["*.tmp", ".venv/"]


def test_sem_backupignore_nao_ha_padroes(tmp_path: Path) -> None:
    """Sem o arquivo, a lista de padrões fica vazia."""
    assert ler_padroes(tmp_path) == []


def test_filtro_com_varios_padroes() -> None:
    """O filtro ignora o caminho que casar com qualquer padrão."""
    ignorar = criar_filtro(["*.tmp", ".venv/"])
    assert ignorar("a.tmp")
    assert ignorar(".venv/x.py")
    assert not ignorar("notas.txt")


def test_filtro_sem_padroes_nao_ignora_nada() -> None:
    """Com a lista vazia, nenhum arquivo fica de fora."""
    assert not criar_filtro([])("qualquer.txt")
