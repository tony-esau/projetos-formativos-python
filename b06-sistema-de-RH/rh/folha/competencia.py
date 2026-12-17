"""A competência: o mês a que uma folha de pagamento se refere."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, order=True)
class Competencia:
    """Um mês de um ano, como 12/2026.

    order=True cria <, <=, > e >= comparando os campos na ordem em que
    foram declarados: primeiro o ano, depois o mês. Assim, 01/2027 vem
    depois de 12/2026, e uma lista de competências pode ser ordenada.
    """

    ano: int
    mes: int

    def __post_init__(self):
        """O mês precisa existir."""

        if not 1 <= self.mes <= 12:
            raise ValueError(f"Mês inválido: {self.mes}")

    @classmethod
    def de_data(cls, dia: date) -> Competencia:
        """A competência do mês de um dia."""

        return cls(dia.year, dia.month)

    @classmethod
    def de_texto(cls, texto: str) -> Competencia:
        """'12/2026' ou '2026-12' viram Competencia(2026, 12)."""

        texto = texto.strip()
        try:
            if "/" in texto:
                mes, ano = texto.split("/")
            else:
                ano, mes = texto.split("-")
            return cls(int(ano), int(mes))
        except ValueError:
            raise ValueError(f"Competência inválida: {texto!r}") from None

    def primeiro_dia(self) -> date:
        """O dia 1 do mês."""

        return date(self.ano, self.mes, 1)

    def ultimo_dia(self) -> date:
        """O último dia do mês (28, 29, 30 ou 31)."""

        # monthrange devolve (dia da semana do dia 1, dias no mês).
        return date(self.ano, self.mes,
                    calendar.monthrange(self.ano, self.mes)[1])

    def chave(self) -> str:
        """'2026-12', o formato gravado no arquivo."""

        return f"{self.ano}-{self.mes:02d}"

    def __str__(self) -> str:
        """'12/2026'."""

        return f"{self.mes:02d}/{self.ano}"
