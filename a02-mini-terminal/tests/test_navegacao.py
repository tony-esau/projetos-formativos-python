"""Testes dos comandos de navegação."""

from pathlib import Path

import pytest

from minishell.sessao import Sessao
from minishell.shell import Shell


def test_onde(shell: Shell, area: Path, capsys) -> None:
    """onde mostra o caminho completo da pasta atual."""
    shell.executar_linha("onde")
    assert capsys.readouterr().out.strip() == str(area)


def test_ir_relativo_e_subir(shell: Shell, sessao: Sessao) -> None:
    """Caminhos relativos e .. funcionam."""
    shell.executar_linha("ir projetos/a01")
    assert sessao.pasta_atual == sessao.inicio / "projetos" / "a01"
    shell.executar_linha("ir ../..")
    assert sessao.pasta_atual == sessao.inicio


def test_ir_absoluto(shell: Shell, sessao: Sessao, area: Path) -> None:
    """Caminhos absolutos funcionam."""
    shell.executar_linha(f'ir "{area / "fotos"}"')
    assert sessao.pasta_atual == area / "fotos"


def test_ir_til_e_sem_argumento(shell: Shell, sessao: Sessao) -> None:
    """~ e ir sozinho levam para a pasta inicial."""
    shell.executar_linha("ir projetos")
    shell.executar_linha("ir ~")
    assert sessao.pasta_atual == sessao.inicio
    shell.executar_linha("ir ~/fotos")
    assert sessao.pasta_atual == sessao.inicio / "fotos"
    shell.executar_linha("ir")
    assert sessao.pasta_atual == sessao.inicio


def test_ir_para_arquivo(shell: Shell, sessao: Sessao, capsys) -> None:
    """Não dá para entrar em um arquivo."""
    shell.executar_linha("ir relatório.md")
    assert "Não é uma pasta" in capsys.readouterr().err
    assert sessao.pasta_atual == sessao.inicio


def test_ir_com_espaco_sem_aspas(shell: Shell, capsys) -> None:
    """Esquecer as aspas gera uma dica em vez de erro estranho."""
    shell.executar_linha("ir minha pasta")
    assert "Use aspas" in capsys.readouterr().err


def test_voltar(shell: Shell, sessao: Sessao, capsys) -> None:
    """voltar alterna entre a pasta atual e a anterior."""
    shell.executar_linha("voltar")
    assert "Não há pasta anterior" in capsys.readouterr().err
    shell.executar_linha("ir projetos")
    shell.executar_linha("voltar")
    assert sessao.pasta_atual == sessao.inicio
    shell.executar_linha("voltar")
    assert sessao.pasta_atual == sessao.inicio / "projetos"


def test_marcar_e_ir_para_favorito(
    shell: Shell, sessao: Sessao, capsys
) -> None:
    """Um favorito leva à pasta marcada, inclusive com subcaminho."""
    shell.executar_linha("ir projetos")
    shell.executar_linha("marcar proj")
    shell.executar_linha("ir ~")
    shell.executar_linha("ir @proj")
    assert sessao.pasta_atual == sessao.inicio / "projetos"
    shell.executar_linha("ir ~")
    shell.executar_linha("ir @proj/a01")
    assert sessao.pasta_atual == sessao.inicio / "projetos" / "a01"
    shell.executar_linha("marcar")
    assert "@proj" in capsys.readouterr().out


def test_favoritos_ficam_salvos(sessao: Sessao) -> None:
    """Os favoritos continuam lá ao abrir um terminal novo."""
    Shell(sessao).executar_linha("marcar raiz")
    nova = Sessao(
        pasta_atual=sessao.inicio / "fotos",
        inicio=sessao.inicio,
        pasta_dados=sessao.pasta_dados,
    )
    Shell(nova).executar_linha("ir @raiz")
    assert nova.pasta_atual == sessao.inicio


def test_favorito_inexistente(shell: Shell, capsys) -> None:
    """Ir para um favorito que não existe explica o problema."""
    shell.executar_linha("ir @nada")
    assert 'O favorito "@nada" não existe' in capsys.readouterr().err


def test_nome_de_favorito_invalido(shell: Shell, capsys) -> None:
    """Nomes com barras ou espaços não são aceitos."""
    shell.executar_linha('marcar "dois nomes"')
    assert "só pode ter" in capsys.readouterr().err


def test_desmarcar(shell: Shell, sessao: Sessao, capsys) -> None:
    """desmarcar remove o favorito."""
    shell.executar_linha("marcar raiz")
    shell.executar_linha("desmarcar raiz")
    assert sessao.ler_favoritos() == {}
    shell.executar_linha("desmarcar raiz")
    assert "não existe" in capsys.readouterr().err


def test_arvore(shell: Shell, capsys) -> None:
    """A árvore mostra pastas primeiro, os traços e o total."""
    shell.executar_linha("arvore")
    assert capsys.readouterr().out == (
        "~/\n"
        "├── fotos/\n"
        "│   └── Praia.JPG\n"
        "├── projetos/\n"
        "│   ├── a01/\n"
        "│   │   └── notas.txt\n"
        "│   └── meu arquivo.txt\n"
        "└── relatório.md\n"
        "\n"
        "3 pastas, 4 arquivos\n"
    )


def test_arvore_com_profundidade(shell: Shell, capsys) -> None:
    """Com -n 1, só o primeiro nível aparece."""
    shell.executar_linha("árvore -n 1")
    saida = capsys.readouterr().out
    assert "fotos/" in saida
    assert "Praia.JPG" not in saida


def test_arvore_opcao_invalida(shell: Shell, capsys) -> None:
    """-n sem número gera uma mensagem clara."""
    shell.executar_linha("arvore -n x")
    assert "Use um número" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("busca", "esperados"),
    [
        ("nota", ["projetos/a01/notas.txt"]),
        ("praia", ["fotos/Praia.JPG"]),
        ("*.txt", ["projetos/a01/notas.txt", "projetos/meu arquivo.txt"]),
        ("a01", ["projetos/a01/"]),
    ],
)
def test_buscar(shell: Shell, capsys, busca: str, esperados: list) -> None:
    """buscar acha por parte do nome, com curinga e sem diferenciar
    maiúsculas."""
    shell.executar_linha(f'buscar "{busca}"')
    saida = capsys.readouterr().out
    for esperado in esperados:
        assert f"  {esperado}\n" in saida
    palavra = "encontrado" if len(esperados) == 1 else "encontrados"
    assert f"{len(esperados)} {palavra}." in saida


def test_buscar_sem_resultado(shell: Shell, capsys) -> None:
    """Quando nada combina, o comando avisa."""
    shell.executar_linha("buscar inexistente")
    assert "Nada encontrado." in capsys.readouterr().out
