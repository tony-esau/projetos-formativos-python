"""O histórico do funcionário: cada mudança vira um evento registrado."""

from dataclasses import dataclass
from datetime import date
from enum import Enum


class TipoEvento(Enum):
    """Os tipos de mudança que ficam no histórico de um funcionário."""

    ADMISSAO = "Admissão"
    REAJUSTE = "Reajuste"
    MUDANCA_DE_CARGO = "Mudança de cargo"
    TRANSFERENCIA = "Transferência"
    PROMOCAO = "Promoção"
    DESLIGAMENTO = "Desligamento"


@dataclass(frozen=True)
class EventoHistorico:
    """Um registro do histórico. Depois de criado, não pode ser alterado.

    O @dataclass cria sozinho o __init__, o __repr__ e o __eq__ a partir
    dos atributos abaixo. O frozen=True deixa o objeto imutável: um
    histórico que pudesse ser editado não serviria de registro.
    """

    data: date
    tipo: TipoEvento
    descricao: str

    def __str__(self) -> str:
        """'05/11/2026 · Admissão · Admitida no setor Financeiro'."""

        return (f"{self.data.strftime('%d/%m/%Y')} · {self.tipo.value} · "
                f"{self.descricao}")