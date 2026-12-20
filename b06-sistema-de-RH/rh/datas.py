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


def somar_meses(dia: date, meses: int) -> date:
    """O mesmo dia, tantos meses depois.

    Se o dia não existe no mês de destino (31 de janeiro mais um mês),
    fica o último dia daquele mês (28 ou 29 de fevereiro).
    """

    total = dia.month - 1 + meses
    ano, mes = dia.year + total // 12, total % 12 + 1
    for ultimo in (31, 30, 29, 28):
        try:
            return date(ano, mes, min(dia.day, ultimo))
        except ValueError:
            continue
    raise ValueError(f"data impossível: {dia} + {meses} meses")
