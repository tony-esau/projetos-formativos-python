"""Um alerta: algo que alguém precisa resolver."""

from dataclasses import dataclass
from enum import Enum


class TipoAlerta(Enum):
    """Os tipos de alerta, do mais urgente ao menos urgente.

    A ordem da declaração é a ordem em que os alertas aparecem.
    """

    FERIAS_VENCIDAS = "Férias vencidas"
    PONTO_ABERTO = "Ponto em aberto"
    FERIAS_SEM_DECISAO = "Férias sem decisão"
    ATESTADO_PENDENTE = "Atestado pendente"
    FERIAS_A_VENCER = "Férias a vencer"
    FALTAS = "Faltas sem justificativa"


@dataclass(frozen=True)
class Alerta:
    """Um alerta sobre um funcionário (pela matrícula)."""

    tipo: TipoAlerta
    matricula: int
    mensagem: str

    def __str__(self) -> str:
        """'[Férias vencidas] Ana Souza: ...'."""

        return f"[{self.tipo.value}] {self.mensagem}"
