"""As telas de benefícios."""

from decimal import Decimal

from rh.beneficios.beneficio import Beneficio, BeneficioFixo, ValeTransporte
from rh.formatacao import formatar_moeda
from rh.pessoas.funcionario import Funcionario

from interface import entrada, tela


def mostrar_beneficios(funcionario: Funcionario):
    """Os benefícios, com o desconto da pessoa e o custo da empresa."""

    salario = funcionario.salario
    linhas = [[str(b), formatar_moeda(b.desconto_funcionario(salario)),
               formatar_moeda(b.custo_empresa(salario))]
              for b in funcionario.beneficios()]
    tela.tabela([("Benefício", 44), ("Você paga", 12), ("Empresa paga", 13)],
                linhas)


def resumo_beneficios(funcionario: Funcionario) -> str:
    """Uma linha para a ficha."""

    nomes = ", ".join(b.nome for b in funcionario.beneficios())
    return f"Benefícios: {nomes or 'nenhum'}"


def ler_beneficio() -> Beneficio | None:
    """Pergunta o tipo e os valores, e devolve o benefício (ou None)."""

    tipo = entrada.escolher_item(
        "Tipo de benefício", ["Vale-transporte", "Outro (valor fixo)"])
    if tipo is None:
        return None
    if tipo == "Vale-transporte":
        tela.texto("\nO desconto é de 6% do salário, sem passar do custo.")
        valor = entrada.ler_decimal("Gasto com passagens por dia")
        dias = entrada.ler_inteiro("Dias de trabalho no mês", 1, 31)
        return ValeTransporte(valor, dias)
    nome = entrada.ler_texto("Nome (ex.: Plano de saúde)")
    valor = entrada.ler_decimal("Valor mensal do benefício")
    texto = entrada.ler_texto("Desconto do funcionário (Enter = 0)",
                              obrigatorio=False)
    desconto = entrada.texto_para_decimal(texto) if texto else Decimal("0")
    return BeneficioFixo(nome, valor, desconto)
