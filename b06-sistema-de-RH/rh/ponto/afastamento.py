"""O afastamento: um intervalo em que o funcionário não trabalha.

Nasce de um atestado validado pelo RH, ou é registrado direto pelo RH
(licença-maternidade, por exemplo). Nos dias de afastamento, o ponto
não cobra jornada, e esses dias não viram falta.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum

from rh.excecoes import AfastamentoInvalido
from rh.ponto.atestado import Atestado


class TipoAfastamento(Enum):
    """O motivo do afastamento."""

    DOENCA = "Doença"
    ACIDENTE_DE_TRABALHO = "Acidente de trabalho"
    MATERNIDADE = "Licença-maternidade"
    PATERNIDADE = "Licença-paternidade"
    OUTRO = "Outro"


@dataclass(frozen=True)
class Afastamento:
    """Um afastamento, do primeiro ao último dia. Imutável.

    O __post_init__ é chamado pelo __init__ que o @dataclass cria,
    logo depois de guardar os campos: é o lugar das validações.
    """

    tipo: TipoAfastamento
    inicio: date
    fim: date
    atestado: Atestado | None = None
    registrado_por: int | None = None

    def __post_init__(self):
        """Confere se as datas fazem sentido."""

        if self.fim < self.inicio:
            raise AfastamentoInvalido(
                "O último dia do afastamento vem antes do primeiro.")

    def dias(self) -> int:
        """Quantos dias corridos, contando o primeiro e o último."""

        return (self.fim - self.inicio).days + 1

    def inclui(self, dia: date) -> bool:
        """True se o dia está dentro do afastamento."""

        return self.inicio <= dia <= self.fim

    def sobrepoe(self, inicio: date, fim: date) -> bool:
        """True se as datas dadas se cruzam com este afastamento."""

        return inicio <= self.fim and self.inicio <= fim

    def __str__(self) -> str:
        """'Doença, de 07/12/2026 a 08/12/2026 (2 dias)'."""

        return (f"{self.tipo.value}, de {self.inicio:%d/%m/%Y} a "
                f"{self.fim:%d/%m/%Y} ({self.dias()} dia(s))")
