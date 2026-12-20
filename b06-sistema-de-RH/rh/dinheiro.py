"""Contas com dinheiro: Decimal e arredondamento em centavos."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENTAVO = Decimal("0.01")


def centavos(valor) -> Decimal:
    """Arredonda para centavos, com 0,005 subindo para 0,01.

    O Decimal arredonda, por padrão, para o par mais próximo
    (2,345 vira 2,34). Em dinheiro, o costume é o meio subir
    (2,345 vira 2,35), e é isso que ROUND_HALF_UP faz.
    """

    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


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
