"""Funções que desenham a tela: limpar, títulos, mensagens e tabelas."""

import os

LARGURA = 60


def limpar():
    """Limpa o terminal (cls no Windows, clear no Linux e no macOS)."""

    os.system("cls" if os.name == "nt" else "clear")


def cabecalho(titulo: str):
    """Mostra um título entre duas linhas."""

    print("=" * LARGURA)
    print(titulo.center(LARGURA))
    print("=" * LARGURA)


def secao(titulo: str):
    """Mostra um subtítulo, mais discreto que o cabeçalho."""

    print(f"\n--- {titulo} ---")


def sucesso(mensagem: str):
    """Mostra uma mensagem de que deu tudo certo."""

    print(f"\n[ok] {mensagem}")


def erro(mensagem: str):
    """Mostra uma mensagem de erro."""

    print(f"\n[erro] {mensagem}")


def tabela(colunas: list[tuple[str, int]], linhas: list[list[str]]):
    """Mostra uma tabela de texto com colunas de largura fixa.

    colunas: pares (título, largura). Textos maiores que a largura são
    cortados e terminam em '…'.
    """

    def celula(texto: str, largura: int) -> str:
        """Ajusta um texto à largura da coluna."""

        texto = str(texto)
        if len(texto) > largura:
            texto = texto[:largura - 1] + "…"
        # :<{largura} alinha à esquerda, completando com espaços.
        return f"{texto:<{largura}}"

    print("  ".join(celula(t, w) for t, w in colunas))
    print("  ".join("-" * w for _, w in colunas))
    for linha in linhas:
        print("  ".join(celula(texto, w)
                        for texto, (_, w) in zip(linha, colunas)))
    if not linhas:
        print("(nada para mostrar)")
