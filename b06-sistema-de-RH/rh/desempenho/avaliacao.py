"""A avaliação de desempenho, feita uma vez por ano pelo gestor."""

from dataclasses import dataclass
from datetime import date
from enum import IntEnum

from rh.excecoes import AvaliacaoInvalida


class Nota(IntEnum):
    """A escala de 1 a 5.

    IntEnum é um Enum cujos valores também são inteiros: Nota.BOA > 2
    funciona, e dá para tirar a média de várias notas. Um Enum comum
    não deixaria comparar nem somar.
    """

    INSATISFATORIA = 1
    ABAIXO_DO_ESPERADO = 2
    DENTRO_DO_ESPERADO = 3
    ACIMA_DO_ESPERADO = 4
    EXCEPCIONAL = 5

    @property
    def descricao(self) -> str:
        """'Acima do esperado', para mostrar.

        Os nomes do Enum não têm acento (INSATISFATORIA), então o texto
        para a tela vem de um dicionário, e não do nome.
        """

        return DESCRICOES[self]

    def pede_comentario(self) -> bool:
        """Notas baixas (1 e 2) e a máxima (5) precisam de justificativa.
        """

        return self in (Nota.INSATISFATORIA, Nota.ABAIXO_DO_ESPERADO,
                        Nota.EXCEPCIONAL)


DESCRICOES = {
    Nota.INSATISFATORIA: "Insatisfatória",
    Nota.ABAIXO_DO_ESPERADO: "Abaixo do esperado",
    Nota.DENTRO_DO_ESPERADO: "Dentro do esperado",
    Nota.ACIMA_DO_ESPERADO: "Acima do esperado",
    Nota.EXCEPCIONAL: "Excepcional",
}


@dataclass(frozen=True)
class Avaliacao:
    """Uma avaliação: a nota do ano, quem avaliou e quando.

    É imutável (frozen): uma avaliação dada não se edita. Se houve um
    erro, o caminho é registrar o fato de outro jeito, e não apagar.
    """

    data: date
    nota: Nota
    avaliador: int
    comentario: str = ""

    def __post_init__(self):
        """Confere a nota e o comentário.

        Num dataclass frozen, self.nota = ... é proibido, até aqui
        dentro. object.__setattr__ passa por cima dessa proteção, e só
        é usado neste momento, enquanto o objeto ainda está nascendo.
        """

        try:
            nota = Nota(self.nota)
        except ValueError:
            raise AvaliacaoInvalida(
                f"A nota vai de 1 a 5, não {self.nota!r}.") from None
        comentario = (self.comentario or "").strip()
        if nota.pede_comentario() and not comentario:
            raise AvaliacaoInvalida(
                f"A nota {nota.value} ({nota.descricao.lower()}) precisa "
                f"de um comentário que a justifique.")
        object.__setattr__(self, "nota", nota)
        object.__setattr__(self, "comentario", comentario)

    @property
    def ano(self) -> int:
        """O ano (ciclo) da avaliação."""

        return self.data.year

    def __str__(self) -> str:
        """'2026: nota 4 (acima do esperado)'."""

        return (f"{self.ano}: nota {self.nota.value} "
                f"({self.nota.descricao.lower()})")
