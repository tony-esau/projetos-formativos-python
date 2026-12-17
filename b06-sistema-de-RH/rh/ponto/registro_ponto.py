"""Um registro de ponto: a hora exata de uma entrada ou de uma saída."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class TipoRegistro(Enum):
    """Entrada ou saída."""

    ENTRADA = "Entrada"
    SAIDA = "Saída"


@dataclass(frozen=True)
class RegistroPonto:
    """Uma batida de ponto. Imutável, como os eventos do histórico."""

    quando: datetime
    tipo: TipoRegistro

    def __str__(self) -> str:
        """'Entrada 08:02'."""

        return f"{self.tipo.value} {self.quando:%H:%M}"
