"""A candidatura de uma pessoa a uma vaga, e as etapas da seleção."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import TYPE_CHECKING

from rh.excecoes import CandidaturaInvalida, TransicaoDeStatusInvalida
from rh.pessoas.candidato import Candidato
from rh.pessoas.pessoa import Pessoa

if TYPE_CHECKING:
    from rh.recrutamento.vaga import Vaga


class EtapaSeletiva(Enum):
    """As etapas do processo seletivo."""

    INSCRITA = "Inscrita"
    TRIAGEM = "Triagem"
    ENTREVISTA = "Entrevista"
    APROVADA = "Aprovada"
    CONTRATADA = "Contratada"
    REPROVADA = "Reprovada"
    DESISTIU = "Desistiu"
    ENCERRADA = "Vaga encerrada"


E = EtapaSeletiva
# Para onde cada etapa pode ir. As que não aparecem como chave são
# finais. ENCERRADA não está aqui: ela vem da vaga, por encerrar().
PROXIMAS = {
    E.INSCRITA: {E.TRIAGEM, E.REPROVADA, E.DESISTIU},
    E.TRIAGEM: {E.ENTREVISTA, E.REPROVADA, E.DESISTIU},
    E.ENTREVISTA: {E.APROVADA, E.REPROVADA, E.DESISTIU},
    E.APROVADA: {E.CONTRATADA, E.DESISTIU},
}
# A ordem do funil, do começo até a contratação.
FUNIL = (E.INSCRITA, E.TRIAGEM, E.ENTREVISTA, E.APROVADA, E.CONTRATADA)


@dataclass(frozen=True)
class RegistroEtapa:
    """Uma passagem de etapa: qual, quando, por quê e por quem."""

    etapa: EtapaSeletiva
    data: date
    observacao: str = ""
    por: int | None = None


class Candidatura:
    """Uma pessoa concorrendo a uma vaga.

    O candidato é uma Pessoa: um Candidato de fora ou um Funcionario,
    numa seleção interna. A candidatura não precisa saber qual dos dois
    é, a não ser para dizer se é interna.
    """

    def __init__(self, candidato: Pessoa, data: date,
                 por: int | None = None):
        """Começa na etapa INSCRITA."""

        self._candidato = candidato
        self._vaga: Vaga | None = None
        self._historico = [RegistroEtapa(E.INSCRITA, data, "", por)]

    @property
    def candidato(self) -> Pessoa:
        """Quem se candidatou."""

        return self._candidato

    @property
    def vaga(self) -> Vaga | None:
        """A vaga, preenchida quando ela recebe a candidatura."""

        return self._vaga

    @property
    def interna(self) -> bool:
        """True se quem concorre já é funcionário."""

        return not isinstance(self._candidato, Candidato)

    @property
    def etapa(self) -> EtapaSeletiva:
        """A etapa atual: a do último registro."""

        return self._historico[-1].etapa

    @property
    def data_inscricao(self) -> date:
        """O dia da inscrição."""

        return self._historico[0].data

    @property
    def ultima_mudanca(self) -> date:
        """O dia da última passagem de etapa."""

        return self._historico[-1].data

    def historico(self) -> list[RegistroEtapa]:
        """Todas as etapas, da inscrição até agora."""

        return list(self._historico)

    def em_andamento(self) -> bool:
        """True enquanto ainda pode mudar de etapa."""

        return self.etapa in PROXIMAS

    def chegou_a(self, etapa: EtapaSeletiva) -> bool:
        """True se a candidatura passou por essa etapa em algum momento.
        """

        return any(r.etapa is etapa for r in self._historico)

    def avancar(self, etapa: EtapaSeletiva, observacao: str = "",
                por: int | None = None, hoje: date | None = None):
        """Passa para a etapa seguinte, pelos caminhos permitidos.

        Reprovar exige uma observação: é o retorno que a pessoa recebe.
        """

        if etapa not in PROXIMAS.get(self.etapa, set()):
            raise TransicaoDeStatusInvalida(
                f"Uma candidatura em {self.etapa.value.lower()} não pode "
                f"ir para {etapa.value.lower()}.")
        observacao = (observacao or "").strip()
        if etapa is E.REPROVADA and not observacao:
            raise CandidaturaInvalida(
                "Para reprovar, escreva o motivo: é o retorno que a "
                "pessoa vai receber.")
        self._registrar(etapa, observacao, por, hoje)

    def _encerrar(self, motivo: str, por: int | None = None,
                  hoje: date | None = None):
        """Fecha a candidatura porque a vaga foi preenchida ou cancelada.
        """

        if self.em_andamento():
            self._registrar(E.ENCERRADA, motivo, por, hoje)

    def _registrar(self, etapa: EtapaSeletiva, observacao: str,
                   por: int | None, hoje: date | None):
        """Acrescenta o registro, sem voltar no tempo."""

        hoje = hoje or date.today()
        if hoje < self.ultima_mudanca:
            raise CandidaturaInvalida(
                "A data vem antes da última mudança de etapa.")
        self._historico.append(RegistroEtapa(etapa, hoje, observacao, por))

    def _restaurar_historico(self, historico: list[RegistroEtapa]):
        """Devolve o histórico gravado. Só o armazenamento usa."""

        self._historico = list(historico)

    def __str__(self) -> str:
        """'Ana Souza (entrevista)'."""

        return f"{self._candidato.nome} ({self.etapa.value.lower()})"
