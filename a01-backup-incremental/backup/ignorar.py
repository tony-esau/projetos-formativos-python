"""Leitura do .backupignore e filtro dos arquivos que ficam de fora.

Regras dos padrões, uma por linha:

- Linhas vazias e linhas que começam com # são ignoradas.
- Padrão terminado em "/" vale para pastas: "__pycache__/" deixa de fora
  tudo que estiver dentro de qualquer pasta com esse nome.
- Padrão com "/" no meio é comparado com o caminho relativo inteiro:
  "docs/rascunhos/*" só vale dentro de docs/rascunhos.
- Os demais padrões são comparados com o nome do arquivo, em qualquer
  pasta: "*.tmp" deixa de fora todos os arquivos .tmp.
"""

from collections.abc import Callable
from fnmatch import fnmatch
from pathlib import Path

NOME_ARQUIVO_IGNORAR = ".backupignore"


def ler_padroes(origem: Path) -> list[str]:
    """Lê os padrões do .backupignore da origem, se ele existir."""
    caminho = origem / NOME_ARQUIVO_IGNORAR
    if not caminho.is_file():
        return []
    padroes = []
    with open(caminho, encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if linha and not linha.startswith("#"):
                padroes.append(linha)
    return padroes


def casa_com_padrao(caminho: str, padrao: str) -> bool:
    """Diz se um caminho relativo (com barras "/") casa com o padrão."""
    partes = caminho.split("/")
    if padrao.endswith("/"):
        nome_pasta = padrao.rstrip("/")
        pastas = partes[:-1]
        return any(fnmatch(pasta, nome_pasta) for pasta in pastas)
    if "/" in padrao:
        return fnmatch(caminho, padrao)
    return fnmatch(partes[-1], padrao)


def criar_filtro(padroes: list[str]) -> Callable[[str], bool]:
    """Cria a função que devolve True para os caminhos a ignorar."""

    def ignorar(caminho: str) -> bool:
        """Devolve True se o caminho casar com algum dos padrões."""
        return any(casa_com_padrao(caminho, padrao) for padrao in padroes)

    return ignorar
