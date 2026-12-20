"""Comandos do próprio terminal e execução de programas do sistema."""

import os
import subprocess

from minishell.registro import (
    ErroComando,
    SairDoShell,
    buscar_comando,
    comando,
    listar_comandos,
)
from minishell.sessao import Sessao

# Códigos de saída que os shells usam para "comando não encontrado":
# 127 no Linux e 9009 no cmd do Windows.
CODIGOS_NAO_ENCONTRADO = {127, 9009}


def executar_externo(sessao: Sessao, linha: str, nome: str) -> None:
    """Executa a linha no shell do sistema, na pasta atual do terminal.

    A saída do programa aparece direto na tela. Usar shell=True permite
    rodar também os comandos próprios do shell do sistema, como o dir do
    Windows.
    """
    resultado = subprocess.run(linha, shell=True, cwd=sessao.pasta_atual)
    if resultado.returncode in CODIGOS_NAO_ENCONTRADO:
        raise ErroComando(
            f'Comando desconhecido: "{nome}". '
            'Digite "ajuda" para ver os comandos.'
        )


@comando("ajuda")
def ajuda(sessao: Sessao, args: list[str]) -> None:
    """Lista os comandos ou explica um deles.

    Uso:
      ajuda           lista todos os comandos
      ajuda COMANDO   mostra a explicação completa do comando
    """
    if args:
        comando_ = buscar_comando(args[0])
        if comando_ is None:
            raise ErroComando(f'O comando "{args[0]}" não existe.')
        print(comando_.ajuda)
        return
    comandos = listar_comandos()
    largura = max(len(comando_.nome) for comando_ in comandos)
    print("Comandos do terminal:")
    for comando_ in comandos:
        print(f"  {comando_.nome:<{largura}}  {comando_.resumo}")
    print('\nDigite "ajuda COMANDO" para mais detalhes. Comandos que não '
          "estão na lista\nsão executados pelo sistema.")


@comando("sair")
def sair(sessao: Sessao, args: list[str]) -> None:
    """Encerra o terminal."""
    raise SairDoShell


@comando("historico", "histórico")
def historico(sessao: Sessao, args: list[str]) -> None:
    """Mostra os comandos digitados, numerados.

    Uso:
      historico      mostra todo o histórico
      historico N    mostra só os últimos N comandos

    Para repetir um comando, use "!!" (o último) ou "!N" (o de número N).
    """
    linhas = sessao.historico
    inicio = 0
    if args:
        if not args[0].isdigit():
            raise ErroComando("Use um número: historico 10")
        inicio = max(0, len(linhas) - int(args[0]))
    largura = len(str(len(linhas)))
    for numero, linha in enumerate(linhas[inicio:], start=inicio + 1):
        print(f"  {numero:>{largura}}  {linha}")


@comando("limpar")
def limpar(sessao: Sessao, args: list[str]) -> None:
    """Limpa a tela."""
    subprocess.run("cls" if os.name == "nt" else "clear", shell=True)
