"""Tabelas progressivas: o INSS e o Imposto de Renda.

As duas são "progressivas", mas a conta é diferente:
- INSS: cada alíquota vale só para a parte do salário dentro da faixa,
  e as partes são somadas (até o teto);
- IRRF: a alíquota da faixa vale para a base inteira, e depois se tira
  uma "parcela a deduzir", que já desconta as faixas de baixo.
Por isso há uma classe abstrata e duas filhas, cada uma com a sua conta.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from rh.dinheiro import centavos


@dataclass(frozen=True)
class FaixaTabela:
    """Uma faixa: vai até 'ate' (None na última) e tem uma alíquota.

    A alíquota é uma fração: Decimal("0.075") quer dizer 7,5%.
    """

    ate: Decimal | None
    aliquota: Decimal
    deducao: Decimal = Decimal("0")

    @classmethod
    def de_dict(cls, dados: dict) -> FaixaTabela:
        """Cria a faixa a partir do dicionário lido do JSON."""

        ate = dados.get("ate")
        return cls(Decimal(ate) if ate is not None else None,
                   Decimal(dados["aliquota"]),
                   Decimal(dados.get("deducao", "0")))


class TabelaProgressiva(ABC):
    """Uma lista de faixas, da menor para a maior."""

    def __init__(self, nome: str, faixas: list[FaixaTabela]):
        """Guarda as faixas, que precisam estar em ordem crescente."""

        limites = [f.ate for f in faixas if f.ate is not None]
        if limites != sorted(limites):
            raise ValueError(f"As faixas de {nome} estão fora de ordem.")
        self.nome = nome
        self._faixas = list(faixas)

    def faixas(self) -> list[FaixaTabela]:
        """Uma cópia das faixas."""

        return list(self._faixas)

    @abstractmethod
    def calcular(self, base: Decimal) -> Decimal:
        """O valor do tributo para a base dada, em centavos."""


class TabelaPorFaixas(TabelaProgressiva):
    """A conta do INSS: cada alíquota só na parte dentro da faixa.

    O limite da última faixa é o teto: acima dele, não há mais desconto.
    """

    def calcular(self, base: Decimal) -> Decimal:
        """Soma alíquota × parte da base em cada faixa."""

        total = Decimal("0")
        inicio = Decimal("0")
        for faixa in self._faixas:
            fim = faixa.ate if faixa.ate is not None else base
            parte = min(base, fim) - inicio
            if parte <= 0:
                break
            total += parte * faixa.aliquota
            inicio = fim
        return centavos(total)

    def teto(self) -> Decimal | None:
        """O limite da última faixa (o teto de contribuição)."""

        return self._faixas[-1].ate


class TabelaComDeducao(TabelaProgressiva):
    """A conta do IRRF: base × alíquota da faixa − parcela a deduzir."""

    def faixa_de(self, base: Decimal) -> FaixaTabela:
        """A faixa em que a base cai."""

        for faixa in self._faixas:
            if faixa.ate is None or base <= faixa.ate:
                return faixa
        return self._faixas[-1]

    def calcular(self, base: Decimal) -> Decimal:
        """O imposto, nunca negativo."""

        faixa = self.faixa_de(base)
        return centavos(max(base * faixa.aliquota - faixa.deducao,
                            Decimal("0")))
