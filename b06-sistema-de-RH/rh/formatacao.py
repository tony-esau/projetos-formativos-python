"""Funções que deixam valores legíveis para mostrar ao usuário."""

from decimal import Decimal


def formatar_cpf(cpf: str) -> str:
    """Deixa o CPF legível: '52998224725' vira '529.982.247-25'."""

    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def formatar_moeda(valor: Decimal) -> str:
    """Formata dinheiro no padrão brasileiro: 1234.5 vira 'R$ 1.234,50'."""

    # O formato ',.2f' usa vírgula no milhar e ponto nos centavos, como nos
    # Estados Unidos. As trocas abaixo invertem para o padrão brasileiro.
    texto = f"{valor:,.2f}"
    texto = texto.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {texto}"