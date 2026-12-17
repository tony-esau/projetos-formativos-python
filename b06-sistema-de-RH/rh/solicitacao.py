"""A base de tudo o que é pedido e depois aprovado ou recusado.

Férias e atestados seguem o mesmo ciclo de vida, então as regras de
status ficam aqui, uma vez só, e as duas classes herdam delas.
"""

from datetime import datetime
from enum import Enum

from rh.excecoes import TransicaoDeStatusInvalida
from rh.pessoas.evento_historico import agora


class StatusSolicitacao(Enum):
    """Os status possíveis de uma solicitação."""

    PENDENTE = "Pendente"
    APROVADA = "Aprovada"
    RECUSADA = "Recusada"
    CANCELADA = "Cancelada"


# Para onde cada status pode ir. RECUSADA e CANCELADA não aparecem como
# chave porque são finais: delas não se sai.
TRANSICOES = {
    StatusSolicitacao.PENDENTE: {StatusSolicitacao.APROVADA,
                                 StatusSolicitacao.RECUSADA,
                                 StatusSolicitacao.CANCELADA},
    StatusSolicitacao.APROVADA: {StatusSolicitacao.CANCELADA},
}


class Solicitacao:
    """Um pedido com status, que só muda pelos caminhos permitidos.

    Guarda também quem decidiu, quando, e o motivo de uma recusa.
    """

    def __init__(self):
        """Toda solicitação nasce pendente."""

        self._status = StatusSolicitacao.PENDENTE
        self._motivo_recusa: str | None = None
        self._decidido_por: int | None = None
        self._decidido_em: datetime | None = None

    @property
    def status(self) -> StatusSolicitacao:
        """O status atual. Muda só por aprovar, recusar e cancelar."""

        return self._status

    @property
    def motivo_recusa(self) -> str | None:
        """O motivo, se foi recusada."""

        return self._motivo_recusa

    @property
    def decidido_por(self) -> int | None:
        """A matrícula de quem aprovou, recusou ou cancelou."""

        return self._decidido_por

    @property
    def decidido_em(self) -> datetime | None:
        """O momento da última mudança de status."""

        return self._decidido_em

    @property
    def ativa(self) -> bool:
        """True se ainda conta: pendente ou aprovada."""

        return self._status in (StatusSolicitacao.PENDENTE,
                                StatusSolicitacao.APROVADA)

    def aprovar(self, por: int | None = None):
        """PENDENTE → APROVADA."""

        self._mudar_status(StatusSolicitacao.APROVADA, por)

    def recusar(self, motivo: str, por: int | None = None):
        """PENDENTE → RECUSADA. O motivo é obrigatório."""

        if not motivo or not motivo.strip():
            raise TransicaoDeStatusInvalida("Informe o motivo da recusa.")
        self._mudar_status(StatusSolicitacao.RECUSADA, por)
        self._motivo_recusa = motivo.strip()

    def cancelar(self, por: int | None = None):
        """PENDENTE ou APROVADA → CANCELADA."""

        self._mudar_status(StatusSolicitacao.CANCELADA, por)

    def _restaurar_status(self, status: StatusSolicitacao,
                          motivo_recusa: str | None,
                          decidido_por: int | None,
                          decidido_em: datetime | None):
        """Devolve o status gravado num arquivo. Só o armazenamento usa.
        """

        self._status = status
        self._motivo_recusa = motivo_recusa
        self._decidido_por = decidido_por
        self._decidido_em = decidido_em

    def _mudar_status(self, novo: StatusSolicitacao, por: int | None):
        """Muda o status, se o caminho for permitido, e guarda quem fez."""

        # get() com set() vazio: status finais não levam a lugar nenhum.
        if novo not in TRANSICOES.get(self._status, set()):
            raise TransicaoDeStatusInvalida(
                f"Uma solicitação {self._status.value.lower()} não pode "
                f"passar a {novo.value.lower()}.")
        self._status = novo
        self._decidido_por = por
        self._decidido_em = agora()
