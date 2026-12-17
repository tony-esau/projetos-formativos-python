"""A classe Pessoa, base de funcionários e candidatos."""

from abc import ABC, abstractmethod

from rh.formatacao import formatar_cpf
from rh.validacao import validar_cpf, validar_email, validar_telefone


class Pessoa(ABC):
    """O que todo funcionário e todo candidato têm em comum.

    É abstrata: não dá para criar uma Pessoa direto, só um Funcionario
    ou um Candidato, que implementam o método papel().
    """

    def __init__(self, nome: str, cpf: str, email: str | None = None,
                 telefone: str | None = None):
        """Cria a pessoa, validando o CPF, o e-mail e o telefone."""

        self.nome = nome.strip()
        self._cpf = validar_cpf(cpf)
        # Estas duas atribuições passam pelos setters lá embaixo, então o
        # e-mail e o telefone já nascem validados.
        self.email = email
        self.telefone = telefone

    # ---------------- CPF: só leitura ----------------
    @property
    def cpf(self) -> str:
        """O CPF, só com os 11 dígitos. Não pode ser alterado."""

        return self._cpf

    # ---------------- e-mail: leitura e escrita com validação ----------
    @property
    def email(self) -> str | None:
        """O e-mail, ou None se não foi informado."""

        return self._email

    @email.setter
    def email(self, valor: str | None):
        """Valida o e-mail antes de guardar. None apaga o e-mail."""

        self._email = None if valor is None else validar_email(valor)

    # ---------------- telefone: leitura e escrita com validação --------
    @property
    def telefone(self) -> str | None:
        """O telefone padronizado, como '+5588999991234', ou None."""

        return self._telefone

    @telefone.setter
    def telefone(self, valor: str | None):
        """Valida e padroniza o telefone antes de guardar."""

        self._telefone = None if valor is None else validar_telefone(valor)

    # ---------------- métodos ----------------
    def atualizar_contato(self, email: str | None = None,
                          telefone: str | None = None):
        """Atualiza o e-mail e/ou o telefone que forem informados.

        Os dois são validados antes de qualquer mudança: se um deles for
        inválido, nenhum dos dois é alterado.
        """

        novo_email = self.email if email is None else validar_email(email)
        novo_telefone = (self.telefone if telefone is None
                         else validar_telefone(telefone))
        self._email = novo_email
        self._telefone = novo_telefone

    @abstractmethod
    def papel(self) -> str:
        """O papel da pessoa no sistema, como 'Funcionário'."""

    def __str__(self) -> str:
        """Texto mostrado no print: 'Ana Souza (Funcionário)'."""

        return f"{self.nome} ({self.papel()})"

    def __repr__(self) -> str:
        """Texto mostrado no terminal interativo e nos testes."""

        nome_da_classe = type(self).__name__
        return (f"{nome_da_classe}(nome={self.nome!r}, "
                f"cpf={formatar_cpf(self.cpf)!r})")
