"""A configuração de uma empresa nova, com o primeiro gerente de RH."""

from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.gerente_rh import GerenteRH
from rh.validacao import validar_cpf, validar_email, validar_telefone

from interface import entrada, tela


def ler_faixa() -> tuple:
    """Lê o mínimo e o máximo até formarem uma faixa válida."""

    while True:
        minimo = entrada.ler_decimal("Salário mínimo do cargo")
        maximo = entrada.ler_decimal("Salário máximo do cargo")
        if minimo <= maximo:
            return minimo, maximo
        tela.erro("O mínimo não pode ser maior que o máximo.")


def configurar_empresa() -> Empresa:
    """Cria a empresa, o setor RH, o cargo e o primeiro gerente de RH.

    O gerente recebe a matrícula 1 e é quem vai admitir os outros.
    """

    tela.limpar()
    tela.cabecalho("Configuração de uma empresa nova")
    empresa = Empresa(entrada.ler_texto("Nome da empresa"))
    setor = Setor("RH")
    empresa.adicionar_setor(setor)

    tela.secao("Cargo do gerente de RH")
    minimo, maximo = ler_faixa()
    cargo = Cargo("Gerente de RH", minimo, maximo)
    empresa.adicionar_cargo(cargo)

    tela.secao("Primeiro gerente de RH")
    nome = entrada.ler_texto("Nome completo")
    cpf = entrada.ler_validado("CPF", validar_cpf)
    while True:
        salario = entrada.ler_decimal("Salário")
        if cargo.aceita_salario(salario):
            break
        tela.erro("O salário precisa estar dentro da faixa do cargo.")
    data = entrada.ler_data("Data de admissão")
    email = entrada.ler_validado("E-mail (Enter pula)", validar_email,
                                 obrigatorio=False)
    telefone = entrada.ler_validado("Telefone (Enter pula)",
                                    validar_telefone, obrigatorio=False)

    gerente = GerenteRH(empresa, nome, cpf, 1, cargo, setor, salario,
                        data, email, telefone)
    empresa.adicionar_funcionario(gerente)
    tela.sucesso(f"{empresa.nome} configurada. Entre com a matrícula 1.")
    entrada.pausar()
    return empresa
