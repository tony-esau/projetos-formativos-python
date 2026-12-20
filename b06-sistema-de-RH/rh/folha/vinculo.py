"""Os vínculos de trabalho: CLT, estágio e PJ (padrão Strategy).

O funcionário TEM um vínculo, em vez de SER CLT ou PJ. Com herança,
seria preciso uma classe para cada combinação (GestorCLT, GestorPJ,
AnalistaCLT...). Com composição, qualquer papel pode ter qualquer
vínculo, e trocar o vínculo é trocar um objeto.

A folha só chama proventos() e descontos(), sem saber qual vínculo é:
cada um responde do seu jeito. Isso é o padrão Strategy.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal

from rh.dinheiro import centavos
from rh.folha.item_holerite import (ItemHolerite, desconto, encargo,
                                    provento)
from rh.folha.tabelas_fiscais import TabelasFiscais


class Vinculo(ABC):
    """O jeito de pagar e de descontar de um tipo de contrato."""

    # Atributos de classe: os mesmos para todos os objetos da classe.
    # Cada filha troca pelos seus. CHAVE é o código gravado no arquivo.
    CHAVE = ""
    DESCRICAO_DO_PAGAMENTO = "Salário"
    # Quem bate ponto tem as faltas descontadas na folha.
    DESCONTA_FALTAS = True
    DIAS_DO_MES = 30
    # O que cada vínculo tem por lei. As filhas trocam o que for
    # diferente. Na Vinculo (a base), vale o mais restrito.
    FGTS = Decimal("0")
    PAGA_FERIAS = False
    TERCO_DE_FERIAS = False
    PAGA_DECIMO_TERCEIRO = False
    PAGA_HORAS_EXTRAS = False
    DESCRICAO_DAS_FERIAS = "Férias"

    @abstractmethod
    def tipo(self) -> str:
        """O nome do vínculo, para mostrar."""

    def proventos(self, valor_mensal: Decimal,
                  dias: int = DIAS_DO_MES) -> list[ItemHolerite]:
        """O que a pessoa recebe no mês, antes dos descontos.

        Num mês incompleto (admissão ou desligamento no meio), o valor
        é proporcional aos dias, contando o mês como 30 dias, como a
        folha costuma fazer.
        """

        if dias >= self.DIAS_DO_MES:
            return [provento(self.DESCRICAO_DO_PAGAMENTO, valor_mensal)]
        valor = centavos(Decimal(valor_mensal) * dias / self.DIAS_DO_MES)
        return [provento(f"{self.DESCRICAO_DO_PAGAMENTO} ({dias} dias)",
                         valor)]

    @abstractmethod
    def descontos(self, rendimentos: Decimal, tabelas: TabelasFiscais,
                  dependentes: int = 0) -> list[ItemHolerite]:
        """Os tributos que a empresa desconta e repassa ao governo."""

    def encargos(self, remuneracao: Decimal) -> list[ItemHolerite]:
        """O que a empresa recolhe além do salário: aqui, o FGTS."""

        if self.FGTS == 0 or remuneracao <= 0:
            return []
        valor = centavos(Decimal(remuneracao) * self.FGTS)
        return [encargo(f"FGTS ({self.FGTS * 100:.0f}%)", valor)]

    def __eq__(self, outro) -> bool:
        """Dois vínculos são iguais se são da mesma classe.

        Os vínculos não guardam dados, então a classe basta.
        """

        return type(self) is type(outro)

    def __hash__(self) -> int:
        """Quem define __eq__ precisa definir __hash__ junto."""

        return hash(type(self))

    def __str__(self) -> str:
        """O nome do vínculo."""

        return self.tipo()


class VinculoCLT(Vinculo):
    """Empregado com carteira assinada: desconta INSS e IRRF.

    Tem tudo o que a CLT garante: FGTS de 8% (Lei 8.036/1990), férias
    com um terço a mais (Constituição, art. 7º, XVII), 13º salário e
    horas extras com 50% a mais (art. 7º, XVI).
    """

    CHAVE = "CLT"
    FGTS = Decimal("0.08")
    PAGA_FERIAS = True
    TERCO_DE_FERIAS = True
    PAGA_DECIMO_TERCEIRO = True
    PAGA_HORAS_EXTRAS = True

    def tipo(self) -> str:
        """'CLT'."""

        return "CLT"

    def descontos(self, rendimentos: Decimal, tabelas: TabelasFiscais,
                  dependentes: int = 0) -> list[ItemHolerite]:
        """INSS sobre os rendimentos, e IRRF depois de tirar o INSS."""

        inss = tabelas.calcular_inss(rendimentos)
        irrf = tabelas.calcular_irrf(rendimentos, inss, dependentes)
        itens = [desconto("INSS", inss)]
        if irrf > 0:
            itens.append(desconto("IRRF", irrf))
        return itens


class VinculoEstagio(Vinculo):
    """Estagiário (Lei 11.788/2008): recebe bolsa e não paga INSS.

    O estagiário não é segurado obrigatório do INSS, mas a bolsa é
    rendimento tributável: o IRRF continua valendo. Não tem FGTS nem
    13º. Tem 30 dias de recesso remunerado por ano, mas sem o terço de
    férias (Lei 11.788/2008, art. 13).
    """

    CHAVE = "ESTAGIO"
    DESCRICAO_DO_PAGAMENTO = "Bolsa-auxílio"
    PAGA_FERIAS = True
    DESCRICAO_DAS_FERIAS = "Recesso remunerado"

    def tipo(self) -> str:
        """'Estágio'."""

        return "Estágio"

    def descontos(self, rendimentos: Decimal, tabelas: TabelasFiscais,
                  dependentes: int = 0) -> list[ItemHolerite]:
        """Só IRRF, sem INSS para deduzir."""

        irrf = tabelas.calcular_irrf(rendimentos, Decimal("0"), dependentes)
        return [desconto("IRRF", irrf)] if irrf > 0 else []


class VinculoPJ(Vinculo):
    """Prestador de serviço com empresa própria (PJ).

    Não é empregado: emite nota fiscal, e os tributos são da empresa
    dele. Por isso, aqui não há descontos.
    """

    CHAVE = "PJ"
    DESCRICAO_DO_PAGAMENTO = "Valor do contrato"
    DESCONTA_FALTAS = False

    def tipo(self) -> str:
        """'PJ'."""

        return "PJ"

    def descontos(self, rendimentos: Decimal, tabelas: TabelasFiscais,
                  dependentes: int = 0) -> list[ItemHolerite]:
        """Nenhum."""

        return []


# Do código gravado no arquivo para a classe do vínculo.
VINCULOS = {classe.CHAVE: classe
            for classe in (VinculoCLT, VinculoEstagio, VinculoPJ)}
