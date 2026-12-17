"""A calculadora da folha: transforma um funcionário num holerite."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from rh.dinheiro import centavos
from rh.folha.competencia import Competencia
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import ItemHolerite, TipoItem, desconto
from rh.folha.tabelas_fiscais import TabelasFiscais

if TYPE_CHECKING:
    from rh.pessoas.funcionario import Funcionario


class CalculadoraFolha:
    """Calcula holerites com as tabelas fiscais de um ano.

    Os passos de cada holerite:
    1. o valor do mês, proporcional se a pessoa entrou ou saiu no meio;
    2. o desconto das faltas sem justificativa (se o vínculo desconta);
    3. os tributos do vínculo, sobre o que sobrou;
    4. a parte do funcionário nos benefícios, que não muda os tributos.
    """

    def __init__(self, tabelas: TabelasFiscais):
        """Guarda as tabelas usadas em todos os cálculos."""

        self._tabelas = tabelas

    @classmethod
    def para(cls, competencia: Competencia) -> CalculadoraFolha:
        """Uma calculadora com as tabelas do ano da competência."""

        return cls(TabelasFiscais.do_ano(competencia.ano))

    @staticmethod
    def periodo_trabalhado(funcionario: Funcionario,
                           competencia: Competencia
                           ) -> tuple[date, date] | None:
        """O primeiro e o último dia de vínculo dentro do mês, ou None.
        """

        inicio = max(funcionario.data_admissao, competencia.primeiro_dia())
        fim = competencia.ultimo_dia()
        if funcionario.data_desligamento is not None:
            fim = min(fim, funcionario.data_desligamento)
        return (inicio, fim) if inicio <= fim else None

    def calcular_holerite(self, funcionario: Funcionario,
                          competencia: Competencia) -> Holerite | None:
        """O holerite do mês, ou None se a pessoa não trabalhou nele."""

        periodo = self.periodo_trabalhado(funcionario, competencia)
        if periodo is None:
            return None
        inicio, fim = periodo
        vinculo = funcionario.vinculo
        holerite = Holerite(competencia, funcionario.matricula,
                            funcionario.nome, funcionario.cargo.nome,
                            funcionario.setor.nome, vinculo.tipo())

        itens = vinculo.proventos(funcionario.salario,
                                  self._dias(inicio, fim, competencia))
        if vinculo.DESCONTA_FALTAS:
            itens += self._faltas(funcionario, inicio, fim)
        base = sum((i.valor if i.tipo is TipoItem.PROVENTO else -i.valor
                    for i in itens), Decimal("0"))
        itens += vinculo.descontos(base, self._tabelas,
                                   funcionario.dependentes_ir)
        for beneficio in funcionario.beneficios():
            itens += beneficio.descontos(funcionario.salario)
        for item in itens:
            holerite.adicionar(item)
        return holerite

    @staticmethod
    def _dias(inicio: date, fim: date, competencia: Competencia) -> int:
        """Dias pagos no mês: 30 se trabalhou o mês todo."""

        if inicio == competencia.primeiro_dia() and \
                fim == competencia.ultimo_dia():
            return 30
        return min((fim - inicio).days + 1, 30)

    @staticmethod
    def _faltas(funcionario: Funcionario, inicio: date,
                fim: date) -> list[ItemHolerite]:
        """O desconto das faltas sem justificativa: 1/30 por falta."""

        faltas = funcionario.faltas(inicio, fim)
        if not faltas:
            return []
        valor = centavos(funcionario.salario * len(faltas) / 30)
        return [desconto(f"Faltas ({len(faltas)} dia(s))", valor)]
