"""Uma meta combinada entre o gestor e a pessoa, com prazo."""

from datetime import date
from enum import Enum

from rh.excecoes import MetaInvalida, TransicaoDeStatusInvalida
from rh.formatacao import formatar_data


class StatusMeta(Enum):
    """Uma meta começa em andamento e termina atingida ou não."""

    EM_ANDAMENTO = "Em andamento"
    ATINGIDA = "Atingida"
    NAO_ATINGIDA = "Não atingida"


class Meta:
    """Descrição, prazo e situação de uma meta.

    Não é um dataclass frozen porque o status muda. Mas só muda por
    concluir(), e uma vez: depois de concluída, a meta fica como está.
    """

    def __init__(self, descricao: str, prazo: date, criada_em: date,
                 definida_por: int | None = None):
        """Cria a meta em andamento. O prazo vem depois da criação."""

        descricao = (descricao or "").strip()
        if not descricao:
            raise MetaInvalida("A meta precisa de uma descrição.")
        if prazo <= criada_em:
            raise MetaInvalida("O prazo precisa ser depois de hoje.")
        self._descricao = descricao
        self._prazo = prazo
        self._criada_em = criada_em
        self._definida_por = definida_por
        self._status = StatusMeta.EM_ANDAMENTO
        self._concluida_em: date | None = None
        self._concluida_por: int | None = None

    @property
    def descricao(self) -> str:
        """O que precisa ser feito."""

        return self._descricao

    @property
    def prazo(self) -> date:
        """Até quando."""

        return self._prazo

    @property
    def criada_em(self) -> date:
        """Quando foi combinada."""

        return self._criada_em

    @property
    def definida_por(self) -> int | None:
        """A matrícula de quem definiu."""

        return self._definida_por

    @property
    def status(self) -> StatusMeta:
        """Em andamento, atingida ou não atingida."""

        return self._status

    @property
    def concluida_em(self) -> date | None:
        """Quando foi concluída, ou None."""

        return self._concluida_em

    @property
    def concluida_por(self) -> int | None:
        """A matrícula de quem concluiu, ou None."""

        return self._concluida_por

    def atrasada(self, hoje: date) -> bool:
        """True se o prazo passou e a meta ainda está em andamento."""

        return self._status is StatusMeta.EM_ANDAMENTO and hoje > self._prazo

    def concluir(self, atingida: bool, hoje: date, por: int | None = None):
        """Fecha a meta como atingida ou não. Só vale uma vez."""

        if self._status is not StatusMeta.EM_ANDAMENTO:
            raise TransicaoDeStatusInvalida(
                f"A meta já foi concluída ({self._status.value}).")
        if hoje < self._criada_em:
            raise MetaInvalida("A meta não pode terminar antes de começar.")
        self._status = (StatusMeta.ATINGIDA if atingida
                        else StatusMeta.NAO_ATINGIDA)
        self._concluida_em = hoje
        self._concluida_por = por

    def _restaurar(self, status: StatusMeta, concluida_em: date | None,
                   concluida_por: int | None):
        """Devolve a situação gravada no arquivo. Só o armazenamento usa.
        """

        self._status = status
        self._concluida_em = concluida_em
        self._concluida_por = concluida_por

    def __str__(self) -> str:
        """'Publicar o relatório (até 31/03/2027, em andamento)'."""

        return (f"{self._descricao} (até {formatar_data(self._prazo)}, "
                f"{self._status.value.lower()})")
