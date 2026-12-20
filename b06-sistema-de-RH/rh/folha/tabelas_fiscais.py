"""As tabelas fiscais de um ano: INSS, IRRF e a redução do IRRF.

Os valores mudam todo ano, então ficam em arquivos JSON na pasta
rh/folha/tabelas/ (um por ano), e não no código. Para um ano novo,
basta acrescentar o arquivo.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from rh.dinheiro import centavos
from rh.excecoes import TabelaFiscalNaoEncontrada
from rh.folha.tabela_progressiva import (FaixaTabela, TabelaComDeducao,
                                         TabelaPorFaixas)

PASTA_TABELAS = Path(__file__).resolve().parent / "tabelas"


@dataclass(frozen=True)
class ReducaoIRRF:
    """A redução do IRRF criada pela Lei 15.270/2025 (a partir de 2026).

    Usa os rendimentos tributáveis do mês (o bruto, antes do INSS):
    - até isencao_ate: reduz até reducao_maxima, zerando o imposto;
    - até transicao_ate: reduz constante − fator × rendimentos;
    - acima disso: não reduz.
    Em nenhum caso a redução passa do próprio imposto.
    """

    isencao_ate: Decimal
    reducao_maxima: Decimal
    transicao_ate: Decimal
    constante: Decimal
    fator: Decimal

    def calcular(self, rendimentos: Decimal, imposto: Decimal) -> Decimal:
        """Quanto tirar do imposto calculado pela tabela."""

        if rendimentos <= self.isencao_ate:
            reducao = self.reducao_maxima
        elif rendimentos <= self.transicao_ate:
            reducao = self.constante - self.fator * rendimentos
        else:
            reducao = Decimal("0")
        return centavos(min(max(reducao, Decimal("0")), imposto))


class TabelasFiscais:
    """Tudo o que a folha precisa saber sobre os tributos de um ano."""

    def __init__(self, ano: int, inss: TabelaPorFaixas,
                 irrf: TabelaComDeducao, deducao_por_dependente: Decimal,
                 desconto_simplificado: Decimal,
                 reducao: ReducaoIRRF | None = None):
        """Junta as tabelas e os valores do ano."""

        self.ano = ano
        self.inss = inss
        self.irrf = irrf
        self.deducao_por_dependente = deducao_por_dependente
        self.desconto_simplificado = desconto_simplificado
        self.reducao = reducao

    @classmethod
    def do_ano(cls, ano: int, pasta: Path = PASTA_TABELAS) -> TabelasFiscais:
        """Lê o arquivo do ano. Construtor alternativo, como o
        a_partir_de do Funcionario.
        """

        arquivo = Path(pasta) / f"{ano}.json"
        if not arquivo.exists():
            raise TabelaFiscalNaoEncontrada(
                f"Não há tabelas de INSS e IRRF para {ano} "
                f"(falta o arquivo {arquivo.name}).")
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        reducao = dados.get("reducao_irrf")
        return cls(
            ano,
            TabelaPorFaixas("INSS", [FaixaTabela.de_dict(f)
                                     for f in dados["inss"]]),
            TabelaComDeducao("IRRF", [FaixaTabela.de_dict(f)
                                      for f in dados["irrf"]]),
            Decimal(dados["deducao_por_dependente"]),
            Decimal(dados["desconto_simplificado"]),
            # ** passa as chaves do dicionário como parâmetros nomeados.
            ReducaoIRRF(**{chave: Decimal(valor)
                           for chave, valor in reducao.items()})
            if reducao else None)

    @classmethod
    def mais_recente_ate(cls, ano: int,
                         pasta: Path = PASTA_TABELAS) -> TabelasFiscais:
        """As tabelas do ano pedido ou, se ainda não existem, as do ano
        anterior mais próximo.

        Serve para um rascunho PROVISÓRIO no começo do ano, antes de a
        portaria do INSS sair. Quem chama confere o .ano do resultado.
        """

        # Os nomes dos arquivos são anos: '2026.json' vira 2026. stem é
        # o nome sem a extensão.
        anos = [int(a.stem) for a in Path(pasta).glob("*.json")
                if a.stem.isdigit() and int(a.stem) <= ano]
        if not anos:
            raise TabelaFiscalNaoEncontrada(
                f"Não há tabelas de INSS e IRRF de {ano} nem de antes.")
        return cls.do_ano(max(anos), pasta)

    def calcular_inss(self, base: Decimal) -> Decimal:
        """O desconto do INSS."""

        return self.inss.calcular(base)

    def base_irrf(self, rendimentos: Decimal, inss: Decimal,
                  dependentes: int = 0) -> Decimal:
        """Os rendimentos menos as deduções, ou menos o desconto
        simplificado, o que for melhor para a pessoa.
        """

        deducoes = inss + dependentes * self.deducao_por_dependente
        return max(rendimentos - max(deducoes, self.desconto_simplificado),
                   Decimal("0"))

    def calcular_irrf(self, rendimentos: Decimal, inss: Decimal,
                      dependentes: int = 0) -> Decimal:
        """O IRRF do mês: a tabela progressiva e depois a redução."""

        base = self.base_irrf(rendimentos, inss, dependentes)
        imposto = self.irrf.calcular(base)
        if self.reducao is not None:
            imposto -= self.reducao.calcular(rendimentos, imposto)
        return centavos(imposto)
