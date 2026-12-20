"""Comandos de navegação: onde, ir, voltar, favoritos, arvore, buscar."""

import os
import re
from fnmatch import fnmatch
from pathlib import Path

from minishell.registro import ErroComando, comando
from minishell.sessao import Sessao

# Profundidade padrão do comando arvore, para não encher a tela.
PROFUNDIDADE_PADRAO = 3
CARACTERES_CORINGA = set("*?[")


@comando("onde")
def onde(sessao: Sessao, args: list[str]) -> None:
    """Mostra a pasta atual."""
    print(sessao.pasta_atual)


@comando("ir")
def ir(sessao: Sessao, args: list[str]) -> None:
    """Entra em uma pasta.

    Uso:
      ir PASTA       entra na pasta (relativa ou absoluta)
      ir ..          sobe uma pasta
      ir ~           vai para a pasta inicial do usuário
      ir @NOME       vai para uma pasta marcada com "marcar"
      ir             sem nada, também vai para a pasta inicial
    """
    if len(args) > 1:
        raise ErroComando('Use aspas para nomes com espaço: ir "minha pasta"')
    destino = sessao.caminho(args[0]) if args else sessao.inicio
    if not destino.exists():
        raise ErroComando(f"A pasta não existe: {destino}")
    if not destino.is_dir():
        raise ErroComando(f"Não é uma pasta: {destino}")
    # Abrir a pasta confere a permissão antes de entrar nela.
    with os.scandir(destino):
        pass
    sessao.mudar_para(destino)


@comando("voltar")
def voltar(sessao: Sessao, args: list[str]) -> None:
    """Volta para a pasta em que você estava antes do último "ir"."""
    if sessao.pasta_anterior is None:
        raise ErroComando("Não há pasta anterior para voltar.")
    if not sessao.pasta_anterior.is_dir():
        raise ErroComando(
            f"A pasta anterior não existe mais: {sessao.pasta_anterior}"
        )
    sessao.mudar_para(sessao.pasta_anterior)
    print(sessao.formatar(sessao.pasta_atual))


@comando("marcar")
def marcar(sessao: Sessao, args: list[str]) -> None:
    """Marca a pasta atual como favorita, ou lista os favoritos.

    Uso:
      marcar         lista os favoritos
      marcar NOME    marca a pasta atual como @NOME

    Depois, "ir @NOME" leva até a pasta de qualquer lugar, e caminhos
    como "@NOME/sub/arquivo.txt" funcionam em todos os comandos.
    """
    favoritos = sessao.ler_favoritos()
    if not args:
        if not favoritos:
            print('Nenhum favorito. Use "marcar NOME" para criar um.')
            return
        largura = max(len(nome) for nome in favoritos) + 1
        for nome in sorted(favoritos):
            print(f"  @{nome:<{largura}} {favoritos[nome]}")
        return
    nome = args[0].lstrip("@")
    if not re.fullmatch(r"[\w-]+", nome):
        raise ErroComando(
            "O nome do favorito só pode ter letras, números, _ e -."
        )
    favoritos[nome] = str(sessao.pasta_atual)
    sessao.gravar_favoritos(favoritos)
    print(f"Pasta marcada como @{nome}.")


@comando("desmarcar")
def desmarcar(sessao: Sessao, args: list[str]) -> None:
    """Remove um favorito criado com "marcar".

    Uso:
      desmarcar NOME
    """
    if not args:
        raise ErroComando("Diga qual favorito remover: desmarcar NOME")
    nome = args[0].lstrip("@")
    favoritos = sessao.ler_favoritos()
    if nome not in favoritos:
        raise ErroComando(f'O favorito "@{nome}" não existe.')
    del favoritos[nome]
    sessao.gravar_favoritos(favoritos)
    print(f"Favorito @{nome} removido.")


def separar_profundidade(args: list[str]) -> tuple[list[str], int]:
    """Tira a opção "-n N" dos argumentos e devolve a profundidade."""
    restantes = []
    profundidade = PROFUNDIDADE_PADRAO
    iterador = iter(args)
    for arg in iterador:
        if arg == "-n":
            valor = next(iterador, "")
            if not valor.isdigit() or int(valor) < 1:
                raise ErroComando("Use um número depois de -n: arvore -n 2")
            profundidade = int(valor)
        else:
            restantes.append(arg)
    return restantes, profundidade


def ordenar_entradas(pasta: Path) -> list[Path]:
    """Lista a pasta com as subpastas primeiro, em ordem alfabética."""
    return sorted(
        pasta.iterdir(),
        key=lambda item: (not item.is_dir(), item.name.lower()),
    )


def desenhar_arvore(
    pasta: Path, prefixo: str, profundidade: int, contagem: dict[str, int]
) -> None:
    """Imprime o conteúdo da pasta com os traços da árvore.

    Chama a si mesma para cada subpasta, até a profundidade pedida.
    """
    try:
        itens = ordenar_entradas(pasta)
    except PermissionError:
        print(f"{prefixo}└── [sem permissão]")
        return
    for posicao, item in enumerate(itens):
        ultimo = posicao == len(itens) - 1
        traco = "└── " if ultimo else "├── "
        if item.is_dir():
            contagem["pastas"] += 1
            print(f"{prefixo}{traco}{item.name}/")
            if profundidade > 1:
                continuacao = "    " if ultimo else "│   "
                desenhar_arvore(
                    item, prefixo + continuacao, profundidade - 1, contagem
                )
        else:
            contagem["arquivos"] += 1
            print(f"{prefixo}{traco}{item.name}")


@comando("arvore", "árvore")
def arvore(sessao: Sessao, args: list[str]) -> None:
    """Mostra as pastas e os arquivos em forma de árvore.

    Uso:
      arvore              árvore da pasta atual, até 3 níveis
      arvore PASTA        árvore de outra pasta
      arvore -n N         mostra até N níveis
    """
    restantes, profundidade = separar_profundidade(args)
    pasta = sessao.caminho(restantes[0]) if restantes else sessao.pasta_atual
    if not pasta.is_dir():
        raise ErroComando(f"Não é uma pasta: {pasta}")
    contagem = {"pastas": 0, "arquivos": 0}
    print(f"{sessao.formatar(pasta)}/")
    desenhar_arvore(pasta, "", profundidade, contagem)
    pastas, arquivos = contagem["pastas"], contagem["arquivos"]
    print(f"\n{pastas} {'pasta' if pastas == 1 else 'pastas'}, "
          f"{arquivos} {'arquivo' if arquivos == 1 else 'arquivos'}")


def montar_padrao(texto: str) -> str:
    """Sem curingas, busca o texto em qualquer parte do nome."""
    if CARACTERES_CORINGA & set(texto):
        return texto.lower()
    return f"*{texto.lower()}*"


@comando("buscar")
def buscar(sessao: Sessao, args: list[str]) -> None:
    """Procura arquivos e pastas pelo nome, nas subpastas também.

    Uso:
      buscar NOME           procura na pasta atual
      buscar NOME PASTA     procura a partir de outra pasta

    Sem curingas, encontra nomes que contenham o texto. Com curingas,
    segue o padrão: "*.py" encontra todos os arquivos .py. Maiúsculas e
    minúsculas são tratadas como iguais.
    """
    if not args:
        raise ErroComando("Diga o que procurar: buscar NOME")
    padrao = montar_padrao(args[0])
    pasta = sessao.caminho(args[1]) if len(args) > 1 else sessao.pasta_atual
    if not pasta.is_dir():
        raise ErroComando(f"Não é uma pasta: {pasta}")
    encontrados = 0
    # O os.walk ignora as pastas sem permissão em vez de parar.
    for raiz, pastas, arquivos in os.walk(pasta):
        # Ordenar a lista no lugar faz o os.walk descer em ordem.
        pastas.sort(key=str.lower)
        for nome in pastas:
            if fnmatch(nome.lower(), padrao):
                caminho = Path(raiz, nome).relative_to(pasta)
                print(f"  {caminho.as_posix()}/")
                encontrados += 1
        for nome in sorted(arquivos, key=str.lower):
            if fnmatch(nome.lower(), padrao):
                caminho = Path(raiz, nome).relative_to(pasta)
                print(f"  {caminho.as_posix()}")
                encontrados += 1
    if encontrados == 0:
        print("Nada encontrado.")
    else:
        print(f"{encontrados} "
              f"{'encontrado' if encontrados == 1 else 'encontrados'}.")
