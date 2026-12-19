"""A calculadora da folha: transforma um funcionário num holerite."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from rh.dinheiro import centavos
from rh.folha.competencia import Competencia
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import (ItemHolerite, TipoItem, desconto,
                                    provento)
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.tipo_folha import TipoFolha
from rh.solicitacao import StatusSolicitacao

if TYPE_CHECKING:
    from rh.pessoas.funcionario import Funcionario

# Um mês conta para o 13º (um "avo") se a pessoa trabalhou nele pelo
# menos 15 dias (Lei 4.090/1962, art. 1º, § 2º).
DIAS_PARA_CONTAR_O_MES = 15


class CalculadoraFolha:
    """Calcula holerites com as tabelas fiscais de um ano.

    Os passos do holerite do mês:
    1. o salário dos dias trabalhados (sem os dias de férias, que são
       pagos adiantados no mês em que as férias começam);
    2. as férias que começam no mês, com o terço constitucional;
    3. as horas extras que o RH mandou pagar;
    4. o desconto das faltas sem justificativa;
    5. os tributos do vínculo, sobre o que sobrou;
    6. os encargos da empresa (o FGTS), que não mudam o líquido;
    7. a parte do funcionário nos benefícios.
    """

    def __init__(self, tabelas: TabelasFiscais):
        """Guarda as tabelas usadas em todos os cálculos."""

        self._tabelas = tabelas

    @property
    def tabelas(self) -> TabelasFiscais:
        """As tabelas em uso (o .ano diz de que ano são)."""

        return self._tabelas

    @classmethod
    def para(cls, competencia: Competencia,
             provisoria: bool = False) -> CalculadoraFolha:
        """Uma calculadora com as tabelas do ano da competência.

        Com provisoria=True, se o ano ainda não tem tabelas, usa as do
        ano anterior mais próximo. A folha sai marcada como provisória
        e não pode ser aprovada.
        """

        if provisoria:
            return cls(TabelasFiscais.mais_recente_ate(competencia.ano))
        return cls(TabelasFiscais.do_ano(competencia.ano))

    @staticmethod
    def periodo_trabalhado(funcionario: Funcionario,
                           competencia: Competencia,
                           ate: date | None = None
                           ) -> tuple[date, date] | None:
        """O primeiro e o último dia de vínculo dentro do mês, ou None.

        ate troca a data de desligamento: a rescisão usa para calcular
        o saldo do mês antes de a pessoa ser desligada.
        """

        inicio = max(funcionario.data_admissao, competencia.primeiro_dia())
        fim = competencia.ultimo_dia()
        saida = ate or funcionario.data_desligamento
        if saida is not None:
            fim = min(fim, saida)
        return (inicio, fim) if inicio <= fim else None

    # ---------------- a folha do mês ----------------
    def calcular_holerite(self, funcionario: Funcionario,
                          competencia: Competencia) -> Holerite | None:
        """O holerite do mês, ou None se a pessoa não trabalhou nele.

        Quem teve rescisão no mês recebe o saldo do mês nela, e não na
        folha (a não ser que a folha já estivesse aprovada antes).
        """

        rescisao = funcionario.rescisao
        if rescisao is not None and rescisao.saldo_na_rescisao and \
                Competencia.de_data(rescisao.data) == competencia:
            return None
        itens = self.itens_do_mes(funcionario, competencia)
        if itens is None:
            return None
        holerite = self._holerite_vazio(funcionario, competencia)
        for item in itens:
            holerite.adicionar(item)
        return holerite

    def itens_do_mes(self, funcionario: Funcionario,
                     competencia: Competencia,
                     ate: date | None = None) -> list[ItemHolerite] | None:
        """Os itens do holerite do mês (None se não trabalhou nele).

        Com ate, o mês termina nesse dia, como num desligamento.
        """

        periodo = self.periodo_trabalhado(funcionario, competencia, ate)
        if periodo is None:
            return None
        inicio, fim = periodo
        vinculo = funcionario.vinculo
        salario = funcionario.salario

        dias = self._dias(inicio, fim, competencia)
        if vinculo.PAGA_FERIAS:
            dias = max(0, dias - self._dias_de_ferias(funcionario, inicio,
                                                      fim))
        itens = vinculo.proventos(salario, dias) if dias else []
        if vinculo.PAGA_FERIAS:
            itens += self._ferias(funcionario, competencia, fim)
        if vinculo.PAGA_HORAS_EXTRAS:
            itens += [provento(p.descricao(), p.valor(salario))
                      for p in funcionario.horas_pagas(competencia)]
        if vinculo.DESCONTA_FALTAS:
            itens += self._faltas(funcionario, inicio, fim)
        base = self._saldo(itens)
        itens += vinculo.descontos(base, self._tabelas,
                                   funcionario.dependentes_ir)
        itens += vinculo.encargos(base)
        for beneficio in funcionario.beneficios():
            itens += beneficio.descontos(salario)
        return itens

    # ---------------- o 13º salário ----------------
    @classmethod
    def avos(cls, funcionario: Funcionario, ano: int) -> int:
        """Quantos meses do ano contam para o 13º (de 0 a 12).

        Conta até dezembro, supondo que a pessoa continue na empresa:
        a 1ª parcela, paga em novembro, já é a metade do 13º do ano.
        """

        avos = 0
        for mes in range(1, 13):
            periodo = cls.periodo_trabalhado(funcionario,
                                             Competencia(ano, mes))
            if periodo and (periodo[1] - periodo[0]).days + 1 >= \
                    DIAS_PARA_CONTAR_O_MES:
                avos += 1
        return avos

    def calcular_decimo_terceiro(self, funcionario: Funcionario, ano: int,
                                 tipo: TipoFolha,
                                 adiantamento: Decimal = Decimal("0")
                                 ) -> Holerite | None:
        """O holerite de uma parcela do 13º, ou None se não cabe.

        1ª parcela: metade do 13º, sem nenhum desconto.
        2ª parcela: o 13º inteiro com INSS e IRRF calculados sobre ele,
        separados do salário do mês, menos o adiantamento da 1ª.

        Quem sai antes de dezembro recebe o 13º proporcional na
        rescisão.
        """

        vinculo = funcionario.vinculo
        competencia = Competencia(ano, tipo.mes)
        if not vinculo.PAGA_DECIMO_TERCEIRO:
            return None
        saida = funcionario.data_desligamento
        if saida is not None and saida <= competencia.ultimo_dia():
            return None
        avos = self.avos(funcionario, ano)
        if avos == 0:
            return None
        integral = centavos(funcionario.salario * avos / 12)
        holerite = self._holerite_vazio(funcionario, competencia, tipo)
        if tipo is TipoFolha.DECIMO_TERCEIRO_1:
            metade = centavos(integral / 2)
            itens = [provento(f"13º salário, adiantamento ({avos}/12)",
                              metade)]
            itens += vinculo.encargos(metade)
        else:
            itens = [provento(f"13º salário ({avos}/12)", integral)]
            itens += vinculo.descontos(integral, self._tabelas,
                                       funcionario.dependentes_ir)
            if adiantamento > 0:
                itens.append(desconto("Adiantamento da 1ª parcela",
                                      adiantamento))
            # O FGTS da 1ª parcela já foi recolhido em novembro.
            itens += vinculo.encargos(integral - adiantamento)
        for item in itens:
            holerite.adicionar(item)
        return holerite

    # ---------------- apoio ----------------
    @staticmethod
    def _holerite_vazio(funcionario: Funcionario, competencia: Competencia,
                        tipo: TipoFolha = TipoFolha.MENSAL) -> Holerite:
        """O cabeçalho do holerite: a fotografia da pessoa."""

        return Holerite(competencia, funcionario.matricula,
                        funcionario.nome, funcionario.cargo.nome,
                        funcionario.setor.nome, funcionario.vinculo.tipo(),
                        tipo)

    @staticmethod
    def _saldo(itens: list[ItemHolerite]) -> Decimal:
        """Proventos menos descontos: a base dos tributos."""

        return sum((i.valor if i.tipo is TipoItem.PROVENTO else -i.valor
                    for i in itens if i.tipo is not TipoItem.ENCARGO),
                   Decimal("0"))

    @staticmethod
    def _dias(inicio: date, fim: date, competencia: Competencia) -> int:
        """Dias pagos no mês: 30 se trabalhou o mês todo."""

        if inicio == competencia.primeiro_dia() and \
                fim == competencia.ultimo_dia():
            return 30
        return min((fim - inicio).days + 1, 30)

    @staticmethod
    def _dias_de_ferias(funcionario: Funcionario, inicio: date,
                        fim: date) -> int:
        """Quantos dias do período caem em férias aprovadas.

        Esses dias saem do salário do mês porque as férias inteiras
        foram pagas, adiantadas, no mês em que começaram.
        """

        return sum(funcionario.em_ferias(inicio + timedelta(days=n))
                   for n in range((fim - inicio).days + 1))

    @staticmethod
    def _ferias(funcionario: Funcionario, competencia: Competencia,
                ate: date | None = None) -> list[ItemHolerite]:
        """As férias aprovadas que começam no mês, com o terço.

        A CLT manda pagar as férias até 2 dias antes do início (art.
        145); por isso elas entram, inteiras, na folha do mês em que
        começam.
        """

        vinculo = funcionario.vinculo
        itens = []
        for pedido in funcionario.solicitacoes_ferias():
            fim = min(competencia.ultimo_dia(), ate or date.max)
            if (pedido.status is StatusSolicitacao.APROVADA
                    and competencia.primeiro_dia() <= pedido.inicio
                    <= fim):
                valor = centavos(funcionario.salario * pedido.dias / 30)
                itens.append(provento(
                    f"{vinculo.DESCRICAO_DAS_FERIAS} ({pedido.dias} dias)",
                    valor))
                if vinculo.TERCO_DE_FERIAS:
                    itens.append(provento("1/3 de férias",
                                          centavos(valor / 3)))
        return itens

    @staticmethod
    def _faltas(funcionario: Funcionario, inicio: date,
                fim: date) -> list[ItemHolerite]:
        """O desconto das faltas sem justificativa: 1/30 por falta."""

        faltas = funcionario.faltas(inicio, fim)
        if not faltas:
            return []
        valor = centavos(funcionario.salario * len(faltas) / 30)
        return [desconto(f"Faltas ({len(faltas)} dia(s))", valor)]
