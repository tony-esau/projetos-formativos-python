"""Contas com dinheiro: Decimal e arredondamento em centavos."""

from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")


def centavos(valor) -> Decimal:
    """Arredonda para centavos, com 0,005 subindo para 0,01.

    O Decimal arredonda, por padrão, para o par mais próximo
    (2,345 vira 2,34). Em dinheiro, o costume é o meio subir
    (2,345 vira 2,35), e é isso que ROUND_HALF_UP faz.
    """

    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)
