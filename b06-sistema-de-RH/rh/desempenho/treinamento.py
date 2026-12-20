"""Um treinamento que a pessoa concluiu."""

from dataclasses import dataclass
from datetime import date

from rh.excecoes import TreinamentoInvalido
from rh.formatacao import formatar_data


@dataclass(frozen=True)
class Treinamento:
    """Nome, carga horária e data de conclusão. Não muda depois."""

    nome: str
    carga_horaria: int
    concluido_em: date
    registrado_por: int | None = None

    def __post_init__(self):
        """Confere o nome e a carga horária."""

        nome = (self.nome or "").strip()
        if not nome:
            raise TreinamentoInvalido("O treinamento precisa de um nome.")
        if not isinstance(self.carga_horaria, int) or \
                self.carga_horaria <= 0:
            raise TreinamentoInvalido(
                "A carga horária é um número inteiro de horas, maior "
                "que zero.")
        object.__setattr__(self, "nome", nome)

    def __str__(self) -> str:
        """'Excel avançado, 20 h, concluído em 10/11/2026'."""

        return (f"{self.nome}, {self.carga_horaria} h, concluído em "
                f"{formatar_data(self.concluido_em)}")
