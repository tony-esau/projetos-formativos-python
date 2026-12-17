"""A classe Candidato: uma pessoa de fora que participa de uma seleção."""

from datetime import date

from rh.excecoes import CandidaturaInvalida
from rh.pessoas.pessoa import Pessoa


class Candidato(Pessoa):
    """Alguém de fora da empresa, cadastrado pelo RH.

    Herda de Pessoa o nome, o CPF e o contato, como o Funcionario. Por
    isso uma candidatura aceita os dois: ela só precisa de uma Pessoa.
    """

    def __init__(self, nome: str, cpf: str, email: str | None = None,
                 telefone: str | None = None,
                 cadastrado_em: date | None = None):
        """Cadastra o candidato. Sem e-mail nem telefone, não há como
        chamar para a entrevista, então um dos dois é obrigatório."""

        super().__init__(nome, cpf, email, telefone)
        if not (self.email or self.telefone):
            raise CandidaturaInvalida(
                "Informe um e-mail ou um telefone para o contato.")
        self._cadastrado_em = cadastrado_em or date.today()

    @property
    def cadastrado_em(self) -> date:
        """Quando o RH cadastrou."""

        return self._cadastrado_em

    def papel(self) -> str:
        """Implementa o método abstrato da Pessoa."""

        return "Candidato(a)"
