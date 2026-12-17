"""Validação e padronização dos dados de uma pessoa.

Cada função recebe o texto digitado e devolve o valor já padronizado.
Se o texto for inválido, levanta a exceção correspondente de
rh.excecoes, com uma mensagem que explica o motivo.
"""

import re

from rh.excecoes import CpfInvalido, EmailInvalido, TelefoneInvalido

PADRAO_CPF = re.compile(r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}")
PADRAO_EMAIL = re.compile(r"[\w.+-]+@(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}")


def validar_cpf(cpf: str) -> str:
    """Confere o CPF e devolve só os dígitos: '529.982.247-25' vira
    '52998224725'.

    Aceita com ou sem pontos e hífen. Recusa CPFs com todos os dígitos
    iguais e CPFs cujos dígitos verificadores não batem.
    """

    cpf = cpf.strip()
    if not PADRAO_CPF.fullmatch(cpf):
        raise CpfInvalido(f"'{cpf}' não está no formato 000.000.000-00")

    digitos = re.sub(r"\D", "", cpf)
    if digitos == digitos[0] * 11:
        raise CpfInvalido(f"o CPF {cpf} tem todos os dígitos iguais")

    # Os dois últimos dígitos são calculados a partir dos anteriores:
    # o primeiro usa os 9 dígitos com pesos de 10 a 2, e o segundo usa
    # os 10 dígitos com pesos de 11 a 2.
    for tamanho in (9, 10):
        pesos = range(tamanho + 1, 1, -1)
        soma = sum(int(d) * p for d, p in zip(digitos[:tamanho], pesos))
        verificador = soma * 10 % 11 % 10
        if verificador != int(digitos[tamanho]):
            raise CpfInvalido(f"o CPF {cpf} não é válido")

    return digitos


def validar_email(email: str) -> str:
    """Confere o e-mail e devolve sem espaços nas pontas."""

    email = email.strip()
    if not PADRAO_EMAIL.fullmatch(email):
        raise EmailInvalido(f"'{email}' não é um e-mail válido")
    return email


def validar_telefone(telefone: str) -> str:
    """Confere o telefone e devolve só com + e dígitos.

    '(88) 99999-1234' vira '+5588999991234'.

    Aceita números brasileiros, com ou sem +55, e internacionais com +.
    Os parênteses só valem em volta do código de área.
    """

    limpo = re.sub(r"[\s-]", "", telefone)
    ddd = r"(?:\(\d{2}\)|\d{2})"
    brasileiro = r"(?:\+?55)?" + ddd + r"9?\d{8}"
    internacional = r"\+\d{8,15}|\+\d{1,3}\(\d{1,4}\)\d{4,12}"
    if not re.fullmatch(brasileiro + "|" + internacional, limpo):
        raise TelefoneInvalido(f"'{telefone.strip()}' não é um telefone "
                               f"válido")

    digitos = re.sub(r"\D", "", limpo)
    if limpo.startswith("+"):
        return "+" + digitos
    if len(digitos) in (10, 11):
        return "+55" + digitos
    return "+" + digitos
