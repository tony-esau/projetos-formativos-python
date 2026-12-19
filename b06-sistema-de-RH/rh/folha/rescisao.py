"""A rescisão: o acerto de contas quando alguém sai da empresa.

O que entra depende do motivo da saída (CLT, arts. 477 a 487):

| Verba                         | Sem justa | Pedido | Justa | Acordo |
|-------------------------------|-----------|--------|-------|--------|
| Saldo de salário do mês       | sim       | sim    | sim   | sim    |
| Aviso prévio indenizado       | sim       | não    | não   | metade |
| Férias vencidas, com o terço  | sim       | sim    | sim   | sim    |
| Férias proporcionais e terço  | sim       | sim    | não   | sim    |
| 13º salário proporcional      | sim       | sim    | não   | sim    |
| Multa do FGTS                 | 40%       | não    | não   | 20%    |

O aviso prévio é de 30 dias, mais 3 por ano completo de casa, até 90
(Lei 12.506/2011). Quando é indenizado, o tempo dele conta para as
férias e o 13º, como se a pessoa ainda trabalhasse (a "projeção").

Os tributos seguem a regra de cada verba: o saldo do mês e o 13º
pagam INSS e IRRF, cada um calculado à parte; as férias indenizadas e
o aviso indenizado não pagam (são indenização, e não salário).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from rh.datas import somar_anos, somar_meses
from rh.dinheiro import centavos
from rh.excecoes import RescisaoInvalida
from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.item_holerite import (ItemHolerite, TipoItem, desconto,
                                    encargo, provento)
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.tipo_folha import TipoFolha
from rh.formatacao import formatar_moeda

if TYPE_CHECKING:
    from rh.organizacao.empresa import Empresa
    from rh.pessoas.funcionario import Funcionario

AVISO_MINIMO = 30
AVISO_POR_ANO = 3
AVISO_MAXIMO = 90
DIAS_PARA_CONTAR_O_MES = 15


class MotivoRescisao(Enum):
    """Por que o contrato terminou. O valor é o texto mostrado."""

    SEM_JUSTA_CAUSA = "Dispensa sem justa causa"
    PEDIDO_DE_DEMISSAO = "Pedido de demissão"
    JUSTA_CAUSA = "Dispensa por justa causa"
    ACORDO = "Acordo entre as partes (art. 484-A)"

    @property
    def tem_aviso_indenizado(self) -> bool:
        """Só a dispensa sem justa causa e o acordo indenizam o aviso."""

        return self in (MotivoRescisao.SEM_JUSTA_CAUSA,
                        MotivoRescisao.ACORDO)

    @property
    def paga_proporcionais(self) -> bool:
        """Na justa causa, a pessoa perde as férias proporcionais e o
        13º proporcional."""

        return self is not MotivoRescisao.JUSTA_CAUSA

    @property
    def multa_do_fgts(self) -> Decimal:
        """40% na dispensa sem justa causa, 20% no acordo, 0 no resto."""

        return {MotivoRescisao.SEM_JUSTA_CAUSA: Decimal("0.40"),
                MotivoRescisao.ACORDO: Decimal("0.20")}.get(self,
                                                            Decimal("0"))


def anos_completos(admissao: date, saida: date) -> int:
    """Anos completos de casa na data da saída."""

    anos = saida.year - admissao.year
    return anos - 1 if somar_anos(admissao, anos) > saida else anos


def dias_de_aviso(admissao: date, saida: date) -> int:
    """30 dias, mais 3 por ano completo de casa, até 90."""

    anos = max(anos_completos(admissao, saida), 0)
    return min(AVISO_MAXIMO, AVISO_MINIMO + AVISO_POR_ANO * anos)


def meses_contados(inicio: date, fim: date) -> int:
    """Meses de inicio a fim; a sobra de 15 dias ou mais vale um mês.

    É a conta das férias proporcionais: cada mês é contado a partir do
    dia em que o período começou (de 10/03 a 09/04, por exemplo).
    """

    if fim < inicio:
        return 0
    meses = 0
    while somar_meses(inicio, meses + 1) - timedelta(days=1) <= fim:
        meses += 1
    sobra = (fim - somar_meses(inicio, meses)).days + 1
    return meses + (1 if sobra >= DIAS_PARA_CONTAR_O_MES else 0)


def avos_do_ano(admissao: date, fim: date) -> int:
    """Os avos do 13º no ano de fim: cada mês do calendário com 15 dias
    ou mais de trabalho (até fim) vale 1/12."""

    avos = 0
    for mes in range(1, fim.month + 1):
        competencia = Competencia(fim.year, mes)
        inicio = max(admissao, competencia.primeiro_dia())
        ultimo = min(fim, competencia.ultimo_dia())
        if (ultimo - inicio).days + 1 >= DIAS_PARA_CONTAR_O_MES:
            avos += 1
    return avos


@dataclass(frozen=True)
class Rescisao:
    """O resultado do acerto: as verbas, os descontos e os encargos.

    Imutável: depois de feita, a rescisão é uma fotografia do dia,
    como o holerite.
    """

    data: date
    motivo: MotivoRescisao
    aviso_indenizado: bool
    dias_de_aviso: int
    # False quando a folha do mês já estava aprovada com o saldo dele.
    saldo_na_rescisao: bool
    itens: tuple[ItemHolerite, ...]
    tabela_ano: int
    calculada_por: int | None = None
    momento: datetime | None = None

    @property
    def data_projetada(self) -> date:
        """O fim do contrato contando o aviso indenizado."""

        if not self.aviso_indenizado:
            return self.data
        return self.data + timedelta(days=self.dias_de_aviso)

    def _soma(self, tipo: TipoItem) -> Decimal:
        """A soma dos itens de um tipo."""

        return sum((i.valor for i in self.itens if i.tipo is tipo),
                   Decimal("0"))

    def total_proventos(self) -> Decimal:
        """Tudo o que a pessoa tem a receber, antes dos descontos."""

        return self._soma(TipoItem.PROVENTO)

    def total_descontos(self) -> Decimal:
        """Os descontos: tributos, benefícios e adiantamentos."""

        return self._soma(TipoItem.DESCONTO)

    def total_encargos(self) -> Decimal:
        """O FGTS e a multa: a empresa deposita, fora do líquido."""

        return self._soma(TipoItem.ENCARGO)

    def liquido(self) -> Decimal:
        """O valor que a pessoa recebe."""

        return self.total_proventos() - self.total_descontos()

    def __str__(self) -> str:
        """'Dispensa sem justa causa em 30/06/2026, líquido de R$ ...'."""

        return (f"{self.motivo.value} em {self.data:%d/%m/%Y}, líquido de "
                f"{formatar_moeda(self.liquido())}")


class CalculadoraRescisao:
    """Calcula a rescisão de alguém sem mudar nada no sistema.

    O cálculo vem antes do desligamento: o RH vê os valores e só então
    confirma. Por isso tudo aqui recebe a data de saída, em vez de ler
    a data de desligamento da pessoa.
    """

    def __init__(self, empresa: Empresa):
        """Guarda a empresa, para ver as folhas já pagas."""

        self._empresa = empresa

    def calcular(self, funcionario: Funcionario, data: date,
                 motivo: MotivoRescisao, aviso_indenizado: bool = True
                 ) -> Rescisao:
        """Monta a rescisão. Levanta RescisaoInvalida se a data não
        serve."""

        self._conferir_data(funcionario, data)
        competencia = Competencia.de_data(data)
        tabelas = TabelasFiscais.mais_recente_ate(data.year)
        folha = CalculadoraFolha(tabelas)
        vinculo = funcionario.vinculo
        indenizado = (aviso_indenizado and motivo.tem_aviso_indenizado
                      and vinculo.PAGA_DECIMO_TERCEIRO)
        dias = dias_de_aviso(funcionario.data_admissao, data)
        if indenizado and motivo is MotivoRescisao.ACORDO:
            # No acordo, metade do aviso (art. 484-A, I, a).
            dias = dias // 2
        projetada = data + timedelta(days=dias) if indenizado else data

        itens: list[ItemHolerite] = []
        saldo_na_rescisao = not self._saldo_ja_pago(funcionario,
                                                    competencia)
        if saldo_na_rescisao:
            itens += folha.itens_do_mes(funcionario, competencia,
                                        data) or []
        if indenizado:
            valor = centavos(funcionario.salario * dias / 30)
            itens.append(provento(f"Aviso prévio indenizado ({dias} dias)",
                                  valor))
            itens += self._renomear(vinculo.encargos(valor),
                                    "sobre o aviso prévio")
        if vinculo.PAGA_FERIAS:
            itens += self._ferias(funcionario, data, projetada, motivo)
        if vinculo.PAGA_DECIMO_TERCEIRO and motivo.paga_proporcionais:
            itens += self._decimo_terceiro(funcionario, data, projetada,
                                           tabelas)
        multa = motivo.multa_do_fgts
        if multa and vinculo.FGTS:
            itens += self._multa(funcionario, itens, multa)
        return Rescisao(data, motivo, indenizado, dias, saldo_na_rescisao,
                        tuple(itens), tabelas.ano)

    # ---------------- conferências ----------------
    def _conferir_data(self, funcionario: Funcionario, data: date):
        """A saída precisa ser depois da admissão e não pode cair num
        mês cuja folha já foi aprovada para um mês seguinte."""

        if not funcionario.ativo:
            raise RescisaoInvalida(f"{funcionario.nome} já foi desligado(a).")
        if data < funcionario.data_admissao:
            raise RescisaoInvalida("A saída não pode ser antes da admissão.")
        mes = Competencia.de_data(data)
        for folha in self._empresa.folhas(TipoFolha.MENSAL):
            if (folha.competencia > mes and folha.status.name != "RASCUNHO"
                    and folha.holerite_de(funcionario.matricula)):
                raise RescisaoInvalida(
                    f"A folha de {folha.competencia} já foi aprovada com "
                    f"{funcionario.nome}: a saída precisa ser depois dela.")

    def _saldo_ja_pago(self, funcionario: Funcionario,
                       competencia: Competencia) -> bool:
        """True se a folha do mês já foi aprovada com a pessoa nela."""

        folha = self._empresa.folha_de(competencia)
        return (folha is not None and folha.status.name != "RASCUNHO"
                and folha.holerite_de(funcionario.matricula) is not None)

    # ---------------- verbas ----------------
    @staticmethod
    def _renomear(itens: list[ItemHolerite], sufixo: str
                  ) -> list[ItemHolerite]:
        """'INSS' vira 'INSS sobre o 13º', por exemplo."""

        return [ItemHolerite(f"{i.descricao} {sufixo}", i.tipo, i.valor)
                for i in itens]

    @staticmethod
    def _dias_livres(periodo, data: date) -> int:
        """Os dias do período que ainda não foram tirados até a saída.

        Pedidos que começariam depois da saída não contam: eles são
        cancelados no desligamento.
        """

        usados = sum(s.dias for s in periodo.solicitacoes()
                     if s.ativa and s.inicio <= data)
        return max(0, periodo.dias_direito - usados)

    def _ferias(self, funcionario: Funcionario, data: date,
                projetada: date, motivo: MotivoRescisao
                ) -> list[ItemHolerite]:
        """As férias vencidas (os períodos completos) e as proporcionais
        (o período em andamento), cada uma com o terço, se houver."""

        vinculo = funcionario.vinculo
        salario = funcionario.salario
        itens = []

        def com_terco(descricao: str, tipo: str, valor: Decimal):
            """A verba e o terço dela, se o vínculo tem terço."""

            itens.append(provento(descricao, valor))
            if vinculo.TERCO_DE_FERIAS:
                itens.append(provento(f"1/3 de férias {tipo}",
                                      centavos(valor / 3)))

        periodos = [p for p in funcionario.periodos_aquisitivos(projetada)
                    if p.fim <= projetada]
        # 'Férias vencidas' ou 'Recesso remunerado vencido': o nome muda
        # com o vínculo, e o adjetivo concorda com ele.
        nome = vinculo.DESCRICAO_DAS_FERIAS
        vencidas, proporcionais = (("vencidas", "proporcionais")
                                   if nome == "Férias"
                                   else ("vencido", "proporcional"))
        for periodo in periodos:
            dias = self._dias_livres(periodo, data)
            if not dias:
                continue
            valor = centavos(salario * dias / 30)
            if data > periodo.limite_para_gozo():
                # Passou do prazo: a empresa paga em dobro (art. 137).
                com_terco(f"{nome} {vencidas} em dobro ({dias} dias, de "
                          f"{periodo.inicio:%d/%m/%Y})", "vencidas",
                          valor * 2)
            else:
                com_terco(f"{nome} {vencidas} ({dias} dias, de "
                          f"{periodo.inicio:%d/%m/%Y})", "vencidas", valor)
        if motivo.paga_proporcionais:
            inicio = (periodos[-1].fim + timedelta(days=1) if periodos
                      else funcionario.data_admissao)
            meses = meses_contados(inicio, projetada)
            if meses:
                com_terco(f"{nome} {proporcionais} ({meses}/12)",
                          "proporcionais", centavos(salario * meses / 12))
        return itens

    def _decimo_terceiro(self, funcionario: Funcionario, data: date,
                         projetada: date, tabelas: TabelasFiscais
                         ) -> list[ItemHolerite]:
        """O 13º proporcional de cada ano até o fim projetado.

        Em geral é um ano só. Com o aviso indenizado passando de
        dezembro, os dias do ano seguinte dão o 13º de lá também.
        """

        itens = []
        for ano in range(data.year, projetada.year + 1):
            itens += self._decimo_terceiro_do_ano(
                funcionario, min(projetada, date(ano, 12, 31)), tabelas,
                ano != data.year)
        return itens

    def _decimo_terceiro_do_ano(self, funcionario: Funcionario, fim: date,
                                tabelas: TabelasFiscais,
                                mostrar_ano: bool) -> list[ItemHolerite]:
        """O 13º proporcional de um ano, com os tributos à parte e menos
        a 1ª parcela, se ela já foi paga."""

        vinculo = funcionario.vinculo
        avos = avos_do_ano(funcionario.data_admissao, fim)
        if not avos:
            return []
        valor = centavos(funcionario.salario * avos / 12)
        de_ano = f" de {fim.year}" if mostrar_ano else ""
        sufixo = f"sobre o 13º{de_ano}"
        itens = [provento(f"13º salário proporcional{de_ano} ({avos}/12)",
                          valor)]
        itens += self._renomear(
            vinculo.descontos(valor, tabelas, funcionario.dependentes_ir),
            sufixo)
        primeira = self._empresa.folha_de(Competencia(fim.year, 11),
                                          TipoFolha.DECIMO_TERCEIRO_1)
        adiantado = Decimal("0")
        if primeira is not None and primeira.status.name != "RASCUNHO":
            holerite = primeira.holerite_de(funcionario.matricula)
            if holerite is not None:
                adiantado = holerite.total_proventos()
                itens.append(desconto("Adiantamento do 13º (1ª parcela)",
                                      adiantado))
        itens += self._renomear(vinculo.encargos(valor - adiantado),
                                sufixo)
        return itens

    def _multa(self, funcionario: Funcionario, itens: list[ItemHolerite],
               percentual: Decimal) -> list[ItemHolerite]:
        """A multa sobre o FGTS: os depósitos das folhas aprovadas mais
        os desta rescisão.

        Os depósitos anteriores ao sistema não estão aqui, então o
        valor real da multa pode ser maior: ele sai do extrato da conta
        do FGTS.
        """

        depositado = sum(
            (h.total_encargos()
             for folha in self._empresa.folhas()
             if folha.status.name != "RASCUNHO"
             for h in [folha.holerite_de(funcionario.matricula)] if h),
            Decimal("0"))
        depositado += sum((i.valor for i in itens
                           if i.tipo is TipoItem.ENCARGO), Decimal("0"))
        if not depositado:
            return []
        return [encargo(f"Multa de {percentual * 100:.0f}% do FGTS",
                        centavos(depositado * percentual))]
