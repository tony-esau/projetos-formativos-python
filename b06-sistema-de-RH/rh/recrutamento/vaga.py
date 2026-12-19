"""A vaga: pedida por um gestor, aberta pelo RH e preenchida no fim."""

from datetime import date
from enum import Enum

from rh.excecoes import (CandidaturaDuplicada, CandidaturaInvalida,
                         TransicaoDeStatusInvalida, VagaFechada)
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.recrutamento.candidatura import Candidatura


class StatusVaga(Enum):
    """O ciclo de vida de uma vaga."""

    SOLICITADA = "Solicitada"
    ABERTA = "Aberta"
    PREENCHIDA = "Preenchida"
    CANCELADA = "Cancelada"


S = StatusVaga
TRANSICOES_VAGA = {
    S.SOLICITADA: {S.ABERTA, S.CANCELADA},
    S.ABERTA: {S.PREENCHIDA, S.CANCELADA},
}


class Vaga:
    """Uma posição a preencher, com as candidaturas recebidas.

    Composição: as candidaturas nascem e ficam dentro da vaga. Cada
    vaga é para uma pessoa; quando alguém é contratado, ela fecha.
    """

    def __init__(self, codigo: int, cargo: Cargo, setor: Setor,
                 descricao: str, interna: bool, criada_em: date,
                 solicitada_por: int | None = None):
        """Cria a vaga como SOLICITADA. O RH abre depois."""

        descricao = (descricao or "").strip()
        if not descricao:
            raise CandidaturaInvalida(
                "A vaga precisa de uma descrição do que a pessoa vai "
                "fazer.")
        self._codigo = codigo
        self._cargo = cargo
        self._setor = setor
        self._descricao = descricao
        self._interna = interna
        self._criada_em = criada_em
        self._solicitada_por = solicitada_por
        self._status = S.SOLICITADA
        self._aberta_em: date | None = None
        self._encerrada_em: date | None = None
        self._motivo = ""
        self._candidaturas: list[Candidatura] = []

    # ---------------- só leitura ----------------
    @property
    def codigo(self) -> int:
        """O número da vaga na empresa."""

        return self._codigo

    @property
    def cargo(self) -> Cargo:
        """O cargo de quem for contratado."""

        return self._cargo

    @property
    def setor(self) -> Setor:
        """O setor onde a pessoa vai trabalhar."""

        return self._setor

    @property
    def descricao(self) -> str:
        """O que a pessoa vai fazer."""

        return self._descricao

    @property
    def interna(self) -> bool:
        """True se só funcionários podem concorrer."""

        return self._interna

    @property
    def criada_em(self) -> date:
        """Quando foi pedida."""

        return self._criada_em

    @property
    def solicitada_por(self) -> int | None:
        """A matrícula de quem pediu."""

        return self._solicitada_por

    @property
    def status(self) -> StatusVaga:
        """Solicitada, aberta, preenchida ou cancelada."""

        return self._status

    @property
    def aberta_em(self) -> date | None:
        """Quando o RH abriu, ou None."""

        return self._aberta_em

    @property
    def encerrada_em(self) -> date | None:
        """Quando foi preenchida ou cancelada, ou None."""

        return self._encerrada_em

    @property
    def motivo(self) -> str:
        """O motivo do cancelamento, se houver."""

        return self._motivo

    # ---------------- ciclo de vida ----------------
    def abrir(self, hoje: date | None = None):
        """SOLICITADA → ABERTA: começa a receber candidaturas."""

        self._mudar(S.ABERTA)
        self._aberta_em = hoje or date.today()

    def preencher(self, hoje: date | None = None, por: int | None = None):
        """ABERTA → PREENCHIDA. As outras candidaturas são encerradas."""

        self._encerrar(S.PREENCHIDA, "Vaga preenchida", hoje, por)

    def cancelar(self, motivo: str, hoje: date | None = None,
                 por: int | None = None):
        """Cancela a vaga, com o motivo."""

        motivo = (motivo or "").strip()
        if not motivo:
            raise CandidaturaInvalida("Diga o motivo do cancelamento.")
        self._encerrar(S.CANCELADA, f"Vaga cancelada: {motivo}", hoje, por)
        self._motivo = motivo

    def _encerrar(self, status: StatusVaga, texto: str, hoje: date | None,
                  por: int | None):
        """Fecha a vaga e as candidaturas que ainda estavam correndo."""

        self._mudar(status)
        self._encerrada_em = hoje or date.today()
        for candidatura in self._candidaturas:
            candidatura._encerrar(texto, por, self._encerrada_em)

    def _mudar(self, novo: StatusVaga):
        """Muda o status pelos caminhos permitidos."""

        if novo not in TRANSICOES_VAGA.get(self._status, set()):
            raise TransicaoDeStatusInvalida(
                f"Uma vaga {self._status.value.lower()} não pode ficar "
                f"{novo.value.lower()}.")
        self._status = novo

    # ---------------- candidaturas ----------------
    def receber(self, candidatura: Candidatura):
        """Aceita uma candidatura, conferindo as regras da vaga."""

        if self._status is not S.ABERTA:
            raise VagaFechada(f"A vaga {self.codigo} está "
                              f"{self._status.value.lower()}.")
        if self._interna and not candidatura.interna:
            raise CandidaturaInvalida(
                "Esta vaga é interna: só funcionários podem concorrer.")
        if self.candidatura_de(candidatura.candidato.cpf) is not None:
            raise CandidaturaDuplicada(
                f"{candidatura.candidato.nome} já concorre a esta vaga.")
        candidatura._vaga = self
        self._candidaturas.append(candidatura)

    def candidaturas(self) -> list[Candidatura]:
        """Todas as candidaturas, pela ordem de inscrição."""

        return list(self._candidaturas)

    def em_andamento(self) -> list[Candidatura]:
        """Só as candidaturas que ainda podem mudar de etapa."""

        return [c for c in self._candidaturas if c.em_andamento()]

    def candidatura_de(self, cpf: str) -> Candidatura | None:
        """A candidatura de quem tem esse CPF, ou None."""

        return next((c for c in self._candidaturas
                     if c.candidato.cpf == cpf), None)

    def _restaurar(self, status: StatusVaga, aberta_em: date | None,
                   encerrada_em: date | None, motivo: str):
        """Devolve a situação gravada. Só o armazenamento usa."""

        self._status = status
        self._aberta_em = aberta_em
        self._encerrada_em = encerrada_em
        self._motivo = motivo

    def __str__(self) -> str:
        """'Vaga 1: Desenvolvedor no setor TI (externa, aberta)'."""

        tipo = "interna" if self._interna else "externa"
        return (f"Vaga {self._codigo}: {self._cargo.nome} no setor "
                f"{self._setor.nome} ({tipo}, "
                f"{self._status.value.lower()})")
