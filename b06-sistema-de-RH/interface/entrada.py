"""Funções que perguntam ao usuário e só devolvem respostas válidas.

Todas repetem a pergunta até receber uma resposta que sirva. Assim, o
resto da interface não precisa conferir o que foi digitado.
"""

import getpass
from collections.abc import Callable
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import TypeVar

from rh.excecoes import ErroRH
from rh.folha.competencia import Competencia

from interface import tela

# T é um tipo qualquer. Em escolher_item, ele diz que a função devolve
# um item do mesmo tipo dos itens da lista recebida.
T = TypeVar("T")


def ler_texto(pergunta: str, obrigatorio: bool = True) -> str | None:
    """Lê um texto. Se não for obrigatório, Enter vazio devolve None."""

    while True:
        texto = input(f"{pergunta}: ").strip()
        if texto:
            return texto
        if not obrigatorio:
            return None
        tela.erro("Este campo é obrigatório.")


def ler_validado(pergunta: str, validar: Callable[[str], str],
                 obrigatorio: bool = True) -> str | None:
    """Lê um texto e passa pela função de validação, até ela aceitar.

    validar é uma função, como validar_cpf. Em Python, funções também
    são valores: podem ser passadas como argumento.
    """

    while True:
        texto = ler_texto(pergunta, obrigatorio)
        if texto is None:
            return None
        try:
            return validar(texto)
        except ErroRH as e:
            tela.erro(str(e) or "Valor inválido.")


def ler_inteiro(pergunta: str, minimo: int | None = None,
                maximo: int | None = None) -> int:
    """Lê um número inteiro, opcionalmente entre mínimo e máximo."""

    while True:
        texto = ler_texto(pergunta)
        try:
            numero = int(texto)
        except ValueError:
            tela.erro("Digite um número inteiro.")
            continue
        if minimo is not None and numero < minimo:
            tela.erro(f"O menor valor aceito é {minimo}.")
        elif maximo is not None and numero > maximo:
            tela.erro(f"O maior valor aceito é {maximo}.")
        else:
            return numero


def texto_para_decimal(texto: str) -> Decimal:
    """'4.500,50', '4500,50' e '4500.50' viram Decimal('4500.50').

    Levanta ValueError se o texto não for um número.
    """

    texto = texto.replace("R$", "").replace(" ", "")
    if "," in texto:
        # Formato brasileiro: o ponto separa milhares e a vírgula, os
        # centavos.
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return Decimal(texto)
    except InvalidOperation:
        raise ValueError(f"{texto!r} não é um valor") from None


def ler_decimal(pergunta: str) -> Decimal:
    """Lê um valor em dinheiro, maior que zero."""

    while True:
        try:
            valor = texto_para_decimal(ler_texto(pergunta))
        except ValueError:
            tela.erro("Digite um valor como 4500,00.")
            continue
        if valor <= 0:
            tela.erro("O valor precisa ser maior que zero.")
        else:
            return valor


def hoje() -> date:
    """A data de hoje. Fica numa função para os testes poderem trocá-la.
    """

    return date.today()


def ler_data(pergunta: str) -> date:
    """Lê uma data dd/mm/aaaa. Enter vazio devolve a data de hoje."""

    while True:
        texto = ler_texto(f"{pergunta} (dd/mm/aaaa, Enter = hoje)",
                          obrigatorio=False)
        if texto is None:
            return date.today()
        try:
            return datetime.strptime(texto, "%d/%m/%Y").date()
        except ValueError:
            tela.erro("Data inválida. Use o formato 31/12/2026.")


def ler_senha(pergunta: str = "Senha") -> str:
    """Lê uma senha sem mostrar o que é digitado na tela."""

    # getpass é chamado pelo módulo (getpass.getpass) para os testes
    # conseguirem trocá-lo por respostas prontas.
    return getpass.getpass(f"{pergunta}: ")


def ler_competencia(pergunta: str) -> Competencia:
    """Lê um mês no formato mm/aaaa. Enter vazio devolve o mês atual."""

    while True:
        texto = ler_texto(f"{pergunta} (mm/aaaa, Enter = mês atual)",
                          obrigatorio=False)
        if texto is None:
            return Competencia.de_data(hoje())
        try:
            return Competencia.de_texto(texto)
        except ValueError:
            tela.erro("Mês inválido. Use o formato 12/2026.")


def ler_hora(pergunta: str) -> time:
    """Lê uma hora no formato hh:mm."""

    while True:
        texto = ler_texto(f"{pergunta} (hh:mm)")
        try:
            return datetime.strptime(texto, "%H:%M").time()
        except ValueError:
            tela.erro("Hora inválida. Use o formato 17:30.")


def confirmar(pergunta: str) -> bool:
    """Pergunta sim ou não. Aceita s, sim, n e não."""

    while True:
        resposta = ler_texto(f"{pergunta} (s/n)").lower()
        if resposta in ("s", "sim"):
            return True
        if resposta in ("n", "nao", "não"):
            return False
        tela.erro("Responda s ou n.")


def escolher_item(titulo: str, itens: list[T],
                  descrever: Callable[[T], str] = str) -> T | None:
    """Mostra os itens numerados e devolve o escolhido.

    0 cancela e devolve None. descrever transforma cada item no texto
    mostrado; por padrão, é o próprio str().
    """

    if not itens:
        tela.erro(f"Não há nada para escolher em: {titulo.lower()}.")
        return None
    tela.secao(titulo)
    for numero, item in enumerate(itens, start=1):
        print(f"  {numero}. {descrever(item)}")
    print("  0. Cancelar")
    numero = ler_inteiro("Escolha", 0, len(itens))
    return None if numero == 0 else itens[numero - 1]


def pausar():
    """Espera o Enter, para dar tempo de ler a tela."""

    input("\nEnter para continuar...")
