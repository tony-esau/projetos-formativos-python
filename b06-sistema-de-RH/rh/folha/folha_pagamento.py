"""A folha de pagamento do mês: todos os holerites, com um status."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from rh.excecoes import FolhaJaAprovada, TransicaoDeStatusInvalida
from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.holerite import Holerite
from rh.folha.tipo_folha import TipoFolha

if TYPE_CHECKING:
    from rh.organizacao.empresa import Empresa


class StatusFolha(Enum):
    """O caminho da folha: rascunho, aprovada e paga, nessa ordem."""

    RASCUNHO = "Rascunho"
    APROVADA = "Aprovada"
    PAGA = "Paga"


# Cada status só avança para o seguinte.
PROXIMO_STATUS = {StatusFolha.RASCUNHO: StatusFolha.APROVADA,
                  StatusFolha.APROVADA: StatusFolha.PAGA}


class FolhaDePagamento:
    """Os holerites de uma competência e o andamento da folha.

    Enquanto é rascunho, a folha pode ser gerada de novo (depois de uma
    correção de ponto, por exemplo). Depois de aprovada, não muda mais.
    """

    def __init__(self, competencia: Competencia,
                 holerites: list[Holerite] | None = None,
                 tipo: TipoFolha = TipoFolha.MENSAL,
                 tabela_ano: int | None = None):
        """Cria a folha como rascunho.

        tabela_ano é o ano das tabelas de INSS e IRRF usadas. Se não é
        o ano da competência, a folha é provisória.
        """

        self.competencia = competencia
        self.tipo = tipo
        self.tabela_ano = tabela_ano or competencia.ano
        self._status = StatusFolha.RASCUNHO
        self._holerites = {h.matricula: h for h in holerites or []}
        # Quem gerou, quem aprovou e quem marcou como paga (matrículas).
        self.gerada_por: int | None = None
        self.aprovada_por: int | None = None
        self.paga_por: int | None = None

    @classmethod
    def gerar(cls, empresa: Empresa, competencia: Competencia,
              calculadora: CalculadoraFolha | None = None,
              tipo: TipoFolha = TipoFolha.MENSAL) -> FolhaDePagamento:
        """Calcula os holerites de todos que trabalharam no mês.

        Na folha mensal, entram também os desligados durante o mês:
        eles recebem os dias trabalhados. Na 2ª parcela do 13º, o que
        foi pago na 1ª é descontado.
        """

        calculadora = calculadora or CalculadoraFolha.para(competencia)
        if tipo is TipoFolha.MENSAL:
            holerites = [calculadora.calcular_holerite(f, competencia)
                         for f in empresa.funcionarios()]
        else:
            primeira = empresa.folha_de(Competencia(competencia.ano, 11),
                                        TipoFolha.DECIMO_TERCEIRO_1)
            holerites = []
            for f in empresa.funcionarios():
                pago = primeira.holerite_de(f.matricula) if primeira \
                    and tipo is TipoFolha.DECIMO_TERCEIRO_2 else None
                adiantamento = pago.total_proventos() if pago \
                    else Decimal("0")
                holerites.append(calculadora.calcular_decimo_terceiro(
                    f, competencia.ano, tipo, adiantamento))
        # O filtro tira os None: quem não recebe nada nesta folha.
        return cls(competencia, [h for h in holerites if h is not None],
                   tipo, calculadora.tabelas.ano)

    @property
    def provisoria(self) -> bool:
        """True se foi calculada com tabelas de outro ano."""

        return self.tabela_ano != self.competencia.ano

    @property
    def status(self) -> StatusFolha:
        """O status atual."""

        return self._status

    def holerites(self) -> list[Holerite]:
        """Os holerites, por matrícula."""

        return [self._holerites[m] for m in sorted(self._holerites)]

    def holerite_de(self, matricula: int) -> Holerite | None:
        """O holerite de uma matrícula, ou None."""

        return self._holerites.get(matricula)

    def total_proventos(self) -> Decimal:
        """A soma dos proventos de todos."""

        return sum((h.total_proventos() for h in self._holerites.values()),
                   Decimal("0"))

    def total_descontos(self) -> Decimal:
        """A soma dos descontos de todos."""

        return sum((h.total_descontos() for h in self._holerites.values()),
                   Decimal("0"))

    def total_liquido(self) -> Decimal:
        """O total que a empresa paga aos funcionários."""

        return self.total_proventos() - self.total_descontos()

    def total_encargos(self) -> Decimal:
        """O FGTS de todos: o que a empresa recolhe além dos salários."""

        return sum((h.total_encargos() for h in self._holerites.values()),
                   Decimal("0"))

    def custo_total(self) -> Decimal:
        """Quanto a folha custa à empresa: os proventos e os encargos."""

        return self.total_proventos() + self.total_encargos()

    def total_por_setor(self) -> dict[str, Decimal]:
        """O total bruto (proventos) de cada setor, em ordem de nome.

        defaultdict cria a chave com Decimal() (zero) na primeira vez
        que ela é usada, sem precisar de um if.
        """

        totais: dict[str, Decimal] = defaultdict(Decimal)
        for holerite in self._holerites.values():
            totais[holerite.setor] += holerite.total_proventos()
        return dict(sorted(totais.items()))

    def conferir_rascunho(self):
        """Levanta FolhaJaAprovada se a folha não é mais rascunho."""

        if self._status is not StatusFolha.RASCUNHO:
            raise FolhaJaAprovada(
                f"A {self.nome()} já está "
                f"{self._status.value.lower()} e não pode ser refeita.")

    def aprovar(self, por: int | None = None):
        """RASCUNHO → APROVADA."""

        self._avancar(StatusFolha.APROVADA)
        self.aprovada_por = por

    def marcar_como_paga(self, por: int | None = None):
        """APROVADA → PAGA."""

        self._avancar(StatusFolha.PAGA)
        self.paga_por = por

    def _avancar(self, novo: StatusFolha):
        """Muda o status, se novo for o seguinte do atual."""

        if PROXIMO_STATUS.get(self._status) is not novo:
            raise TransicaoDeStatusInvalida(
                f"Uma folha {self._status.value.lower()} não pode passar "
                f"a {novo.value.lower()}.")
        self._status = novo

    def _restaurar_status(self, status: StatusFolha, gerada_por: int | None,
                          aprovada_por: int | None, paga_por: int | None):
        """Devolve o status gravado num arquivo. Só o armazenamento usa.
        """

        self._status = status
        self.gerada_por = gerada_por
        self.aprovada_por = aprovada_por
        self.paga_por = paga_por

    def nome(self) -> str:
        """'folha de 12/2026' ou 'folha de 12/2026 (13º salário, 2ª
        parcela)'."""

        tipo = "" if self.tipo is TipoFolha.MENSAL else f" ({self.tipo.value})"
        return f"folha de {self.competencia}{tipo}"

    def __str__(self) -> str:
        """'Folha de 12/2026: rascunho, 7 holerite(s)', mais o tipo e
        o aviso de provisória quando for o caso."""

        texto = (f"{self.nome().capitalize()}: "
                 f"{self._status.value.lower()}, "
                 f"{len(self._holerites)} holerite(s)")
        if self.provisoria:
            texto += f", provisória (tabelas de {self.tabela_ano})"
        return texto
