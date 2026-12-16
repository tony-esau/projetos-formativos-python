"""Exceções do sistema de RH.

Todas herdam de ErroRH. Assim, um único except ErroRH captura qualquer
erro de regra do sistema, sem engolir erros de programação, como um
TypeError.
"""


class ErroRH(Exception):
    """Erro base do sistema de RH."""


class CpfInvalido(ErroRH):
    """O CPF não tem 11 dígitos ou os dígitos verificadores não batem."""


class EmailInvalido(ErroRH):
    """O e-mail não está num formato válido."""


class TelefoneInvalido(ErroRH):
    """O telefone não está num formato válido."""


class CpfDuplicado(ErroRH):
    """Já existe uma pessoa cadastrada com esse CPF."""


class FaixaSalarialInvalida(ErroRH):
    """O mínimo da faixa salarial é maior que o máximo, ou não é positivo."""


class SalarioForaDaFaixa(ErroRH):
    """O salário está fora da faixa salarial do cargo."""


class FuncionarioDesligado(ErroRH):
    """A ação não vale para um funcionário que já foi desligado."""


class FuncionarioNaoEncontrado(ErroRH):
    """Nenhum funcionário tem a matrícula ou o CPF procurado."""