"""Os tipos de folha: a do mês e as duas parcelas do 13º salário."""

from enum import Enum


class TipoFolha(Enum):
    """Uma competência pode ter mais de uma folha: a de novembro tem a
    folha do mês e a 1ª parcela do 13º; a de dezembro, a 2ª."""

    MENSAL = "Mensal"
    DECIMO_TERCEIRO_1 = "13º salário, 1ª parcela"
    DECIMO_TERCEIRO_2 = "13º salário, 2ª parcela"

    @property
    def mes(self) -> int | None:
        """O mês em que cada parcela do 13º é paga (None na mensal).

        A 1ª parcela vai até 30 de novembro, e a 2ª até 20 de dezembro
        (Lei 4.749/1965).
        """

        return {TipoFolha.DECIMO_TERCEIRO_1: 11,
                TipoFolha.DECIMO_TERCEIRO_2: 12}.get(self)
