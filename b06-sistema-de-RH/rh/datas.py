"""Contas com datas que o módulo datetime não faz sozinho."""

from datetime import date


def somar_anos(dia: date, anos: int) -> date:
    """O mesmo dia, tantos anos depois (ou antes, se anos < 0).

    29 de fevereiro vira 28 de fevereiro quando o ano de destino não
    é bissexto, porque esse dia não existe nele.
    """

    try:
        return dia.replace(year=dia.year + anos)
    except ValueError:
        return dia.replace(year=dia.year + anos, day=28)
