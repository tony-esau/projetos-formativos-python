"""Comandos do próprio terminal e execução de programas do sistema."""

import os
import re
import subprocess
from typing import IO

from minishell.comandos.arquivos import (
    exigir_existente,
    tamanho_da_pasta,
)
from minishell.formatacao import formatar_tamanho
from minishell.registro import (
    ErroComando,
    SairDoShell,
    buscar_comando,
    comando,
    listar_comandos,
)
from minishell.sessao import Sessao

# Largura da barra do comando tamanho.
LARGURA_BARRA = 20

# Códigos de saída que os shells usam para "comando não encontrado":
# 127 no Linux e 9009 no cmd do Windows.
CODIGOS_NAO_ENCONTRADO = {127, 9009}


def executar_externo(
    sessao: Sessao, linha: str, nome: str, destino: IO | None = None
) -> int:
    """Executa a linha no shell do sistema, na pasta atual do terminal.

    A saída do programa vai para a tela ou, se destino for um arquivo
    aberto, para esse arquivo. Usar shell=True permite rodar também os
    comandos próprios do shell do sistema, como o dir do Windows.
    Devolve o código de saída do programa (0 quando deu certo).
    """
    resultado = subprocess.run(
        linha, shell=True, cwd=sessao.pasta_atual, stdout=destino
    )
    if resultado.returncode in CODIGOS_NAO_ENCONTRADO:
        raise ErroComando(
            f'Comando desconhecido: "{nome}". '
            'Digite "ajuda" para ver os comandos.'
        )
    return resultado.returncode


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


@comando("tamanho")
def tamanho(sessao: Sessao, args: list[str]) -> None:
    """Mostra quanto espaço ocupa cada item de uma pasta.

    Uso:
      tamanho            itens da pasta atual, do maior para o menor
      tamanho PASTA      itens de outra pasta

    Cada pasta conta com tudo o que tem dentro. A barra mostra a
    proporção de cada item em relação ao total.
    """
    pasta = (
        exigir_existente(sessao, args[0]) if args else sessao.pasta_atual
    )
    if not pasta.is_dir():
        raise ErroComando(f"Não é uma pasta: {pasta}")
    itens = []
    for item in pasta.iterdir():
        if item.is_dir():
            itens.append((tamanho_da_pasta(item), item.name + "/"))
        else:
            itens.append((item.stat().st_size, item.name))
    if not itens:
        print("(pasta vazia)")
        return
    itens.sort(key=lambda par: (-par[0], par[1].lower()))
    total = sum(tamanho_ for tamanho_, _ in itens)
    for tamanho_, nome in itens:
        proporcao = tamanho_ / total if total else 0
        barra = "█" * round(proporcao * LARGURA_BARRA)
        print(f"  {formatar_tamanho(tamanho_):>10}  "
              f"{barra:<{LARGURA_BARRA}}  {nome}")
    print(f"  {formatar_tamanho(total):>10}  total")


@comando("apelido")
def apelido(sessao: Sessao, args: list[str]) -> None:
    """Cria atalhos pessoais para comandos, salvos entre sessões.

    Uso:
      apelido                       lista os apelidos
      apelido NOME "COMANDO"        cria ou troca um apelido
      apelido -r NOME               remove um apelido

    Exemplo: apelido testar "pytest -q". Depois, "testar" roda
    "pytest -q", e "testar -x" roda "pytest -q -x". Um apelido pode
    usar "&&": apelido salvar "git add . && git commit".
    """
    apelidos = sessao.ler_apelidos()
    if not args:
        if not apelidos:
            print('Nenhum apelido. Exemplo: apelido testar "pytest -q"')
            return
        largura = max(len(nome) for nome in apelidos)
        for nome in sorted(apelidos):
            print(f"  {nome:<{largura}}  =  {apelidos[nome]}")
        return
    if args[0] == "-r":
        if len(args) != 2 or args[1] not in apelidos:
            raise ErroComando("Diga um apelido existente: apelido -r NOME")
        del apelidos[args[1]]
        sessao.gravar_apelidos(apelidos)
        print(f'Apelido "{args[1]}" removido.')
        return
    if len(args) != 2:
        raise ErroComando('Use: apelido NOME "COMANDO" (com aspas)')
    nome, texto = args
    if not re.fullmatch(r"[\w-]+", nome):
        raise ErroComando(
            "O nome do apelido só pode ter letras, números, _ e -."
        )
    if buscar_comando(nome) is not None:
        raise ErroComando(f'"{nome}" já é um comando do terminal.')
    apelidos[nome] = texto
    sessao.gravar_apelidos(apelidos)
    print(f'Apelido criado: {nome} = {texto}')
