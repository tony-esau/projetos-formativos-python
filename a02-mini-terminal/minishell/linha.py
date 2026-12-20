"""Análise da linha digitada: aspas, histórico, apelidos, && e >."""

import re
import shlex

from minishell.registro import ErroComando


def dividir(linha: str) -> list[str]:
    """Quebra a linha em partes, respeitando aspas.

    'ler "meu arquivo.txt"' vira ['ler', 'meu arquivo.txt']. As barras
    invertidas são mantidas, para que caminhos do Windows como
    C:\\Users funcionem, e o # não é tratado como comentário.
    """
    analisador = shlex.shlex(linha, posix=True)
    analisador.whitespace_split = True
    analisador.escape = ""
    analisador.commenters = ""
    try:
        return list(analisador)
    except ValueError as erro:
        raise ErroComando("Há aspas abertas sem fechar.") from erro


def expandir_historico(linha: str, historico: list[str]) -> str:
    """Troca "!!" pelo último comando e "!N" pelo comando de número N.

    O que vier depois é mantido: "!! -d" repete o último comando
    acrescentando "-d".
    """
    if linha.startswith("!!"):
        if not historico:
            raise ErroComando("O histórico está vazio.")
        return historico[-1] + linha[2:]
    numero = re.match(r"!(\d+)", linha)
    if numero:
        indice = int(numero.group(1))
        if not 1 <= indice <= len(historico):
            raise ErroComando(f"Não há comando {indice} no histórico.")
        return historico[indice - 1] + linha[numero.end():]
    return linha


def posicoes_fora_das_aspas(linha: str) -> list[int]:
    """Devolve as posições dos caracteres que não estão entre aspas.

    Serve para achar "&&" e ">" sem confundir com os que fazem parte de
    um texto entre aspas, como em: procurar "a > b".
    """
    posicoes = []
    aspas_abertas = ""
    for posicao, caractere in enumerate(linha):
        if aspas_abertas:
            if caractere == aspas_abertas:
                aspas_abertas = ""
        elif caractere in "\"'":
            aspas_abertas = caractere
        else:
            posicoes.append(posicao)
    return posicoes


def separar_encadeamento(linha: str) -> list[str]:
    """Separa a linha nos "&&" que estão fora das aspas.

    "criarpasta x && ir x" vira ["criarpasta x", "ir x"].
    """
    livres = set(posicoes_fora_das_aspas(linha))
    partes = []
    inicio = 0
    posicao = 0
    while posicao < len(linha) - 1:
        if (
            linha[posicao:posicao + 2] == "&&"
            and posicao in livres
            and posicao + 1 in livres
        ):
            partes.append(linha[inicio:posicao].strip())
            inicio = posicao + 2
            posicao += 2
        else:
            posicao += 1
    partes.append(linha[inicio:].strip())
    if len(partes) > 1 and not all(partes):
        raise ErroComando('Falta um comando antes ou depois de "&&".')
    return partes


def separar_redirecionamento(
    segmento: str,
) -> tuple[str, str | None, str]:
    """Separa o comando do arquivo de saída indicado com > ou >>.

    Devolve (comando, arquivo, modo). O modo é "w" para ">" (substitui o
    arquivo) e "a" para ">>" (acrescenta no fim). Sem redirecionamento,
    o arquivo é None.
    """
    for posicao in posicoes_fora_das_aspas(segmento):
        if segmento[posicao] != ">":
            continue
        acrescentar = segmento[posicao:posicao + 2] == ">>"
        resto = segmento[posicao + (2 if acrescentar else 1):]
        destino = dividir(resto)
        if len(destino) != 1:
            raise ErroComando(
                'Depois de ">" vem um único arquivo: listar > lista.txt'
            )
        comando = segmento[:posicao].strip()
        if not comando:
            raise ErroComando('Falta o comando antes de ">".')
        return comando, destino[0], "a" if acrescentar else "w"
    return segmento, None, "w"


def expandir_apelido(segmento: str, apelidos: dict[str, str]) -> str:
    """Troca a primeira palavra pelo apelido correspondente, se houver.

    Com o apelido testar = "pytest -q", a linha "testar -x" vira
    "pytest -q -x".
    """
    encontrado = re.match(r"\s*([\w-]+)(?=\s|$)(.*)", segmento, re.DOTALL)
    if encontrado and encontrado.group(1) in apelidos:
        return apelidos[encontrado.group(1)] + encontrado.group(2)
    return segmento
