"""Um alerta: algo que alguém precisa resolver."""

from dataclasses import dataclass
from enum import Enum


class TipoAlerta(Enum):
    """Os tipos de alerta, do mais urgente ao menos urgente.

    A ordem da declaração é a ordem em que os alertas aparecem.
    """

    FERIAS_VENCIDAS = "Férias vencidas"
    PONTO_ABERTO = "Ponto em aberto"
    FERIAS_SEM_DECISAO = "Férias sem decisão"
    ATESTADO_PENDENTE = "Atestado pendente"
    FERIAS_A_VENCER = "Férias a vencer"
    FALTAS = "Faltas sem justificativa"
    META_ATRASADA = "Meta atrasada"
    VAGA_SOLICITADA = "Vaga esperando o RH"
    # Avisos pessoais: novidades que só a própria pessoa vê.
    NOVA_META = "Meta nova"
    META_CONCLUIDA = "Meta concluída"
    NOVA_AVALIACAO = "Avaliação recebida"
    CANDIDATURA = "Candidatura"


# Os tipos que são novidade para a própria pessoa, e não pendência para
# o RH ou para o gestor resolver. Um frozenset é um conjunto que não
# muda: serve bem para uma constante.
PESSOAIS = frozenset({TipoAlerta.NOVA_META, TipoAlerta.META_CONCLUIDA,
                      TipoAlerta.NOVA_AVALIACAO, TipoAlerta.CANDIDATURA})


@dataclass(frozen=True)
class Alerta:
    """Um alerta sobre um funcionário (pela matrícula)."""

    tipo: TipoAlerta
    matricula: int
    mensagem: str

    @property
    def chave(self) -> str:
        """Um texto que identifica o alerta, para lembrar que foi lido."""

        return f"{self.tipo.name}:{self.mensagem}"

    @property
    def pessoal(self) -> bool:
        """True se é novidade para a própria pessoa (não pendência)."""

        return self.tipo in PESSOAIS

    def __str__(self) -> str:
        """'[Férias vencidas] Ana Souza: ...'."""

        return f"[{self.tipo.value}] {self.mensagem}"
