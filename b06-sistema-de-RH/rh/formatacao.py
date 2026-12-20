"""Funções que deixam valores legíveis para mostrar ao usuário."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal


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


def formatar_horas(duracao: timedelta, sinal: bool = False) -> str:
    """timedelta(hours=3, minutes=20) vira '3h20'.

    Com sinal=True, mostra '+3h20' ou '-0h45', útil para saldos.
    """

    minutos = round(duracao.total_seconds() / 60)
    prefixo = "-" if minutos < 0 else ("+" if sinal else "")
    # divmod devolve o quociente e o resto de uma vez: horas e minutos.
    horas, resto = divmod(abs(minutos), 60)
    return f"{prefixo}{horas}h{resto:02d}"


DIAS_DA_SEMANA = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")


def formatar_dia(dia: date, com_ano: bool = False) -> str:
    """'ter 15/12' (ou 'ter 15/12/2026').

    O %a do strftime daria o nome em inglês, conforme o idioma do
    sistema; a tupla garante o português em qualquer computador.
    """

    formato = "%d/%m/%Y" if com_ano else "%d/%m"
    return f"{DIAS_DA_SEMANA[dia.weekday()]} {dia.strftime(formato)}"


def arredondar(valor: Decimal, casas: int) -> Decimal:
    """Arredonda com o meio subindo: 12,345 com 2 casas vira 12,35.

    O :.2f do f-string arredondaria 12,345 para 12,34 (o par mais
    próximo), por isso o quantize com ROUND_HALF_UP vem antes.
    """

    return Decimal(valor).quantize(Decimal(1).scaleb(-casas),
                                   rounding=ROUND_HALF_UP)


def formatar_decimal(valor: Decimal, casas: int = 2) -> str:
    """0.333 vira '0,33' (com casas=2)."""

    return f"{arredondar(valor, casas)}".replace(".", ",")


def formatar_percentual(valor: Decimal, casas: int = 1) -> str:
    """12.345 vira '12,3%' (com casas=1)."""

    return f"{formatar_decimal(valor, casas)}%"


def formatar_data(dia: date) -> str:
    """date(2026, 12, 17) vira '17/12/2026'."""

    return dia.strftime("%d/%m/%Y")


MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
DIAS_POR_EXTENSO = ("segunda-feira", "terça-feira", "quarta-feira",
                    "quinta-feira", "sexta-feira", "sábado", "domingo")


def formatar_data_por_extenso(dia: date) -> str:
    """'quinta-feira, 17 de dezembro de 2026'."""

    return (f"{DIAS_POR_EXTENSO[dia.weekday()]}, {dia.day} de "
            f"{MESES[dia.month - 1]} de {dia.year}")
