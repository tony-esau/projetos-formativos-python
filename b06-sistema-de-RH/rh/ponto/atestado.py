"""O atestado: o funcionário envia, e o analista de RH valida ou recusa.

Um atestado é um dado de saúde, que a LGPD trata como dado sensível
(art. 11). Por isso, o sistema guarda só o necessário: as datas e o
nome do arquivo entregue. O diagnóstico (CID) não é pedido nem guardado.
"""

from datetime import date, timedelta

from rh.solicitacao import Solicitacao


class Atestado(Solicitacao):
    """Um atestado de tantos dias a partir de um dia.

    Herda de Solicitacao o ciclo de status, como as férias: nasce
    pendente e o RH aprova (valida) ou recusa.
    """

    def __init__(self, inicio: date, dias: int, arquivo: str,
                 data_envio: date):
        """Cria o atestado. As regras são conferidas pelo Funcionario."""

        super().__init__()
        self._inicio = inicio
        self._dias = dias
        self._arquivo = arquivo
        self._data_envio = data_envio

    @property
    def inicio(self) -> date:
        """O primeiro dia coberto pelo atestado."""

        return self._inicio

    @property
    def dias(self) -> int:
        """Quantos dias corridos."""

        return self._dias

    @property
    def arquivo(self) -> str:
        """O nome do arquivo entregue (foto ou PDF do atestado)."""

        return self._arquivo

    @property
    def data_envio(self) -> date:
        """O dia em que o atestado foi enviado."""

        return self._data_envio

    def fim(self) -> date:
        """O último dia coberto."""

        return self._inicio + timedelta(days=self._dias - 1)

    def __str__(self) -> str:
        """'07/12/2026 a 08/12/2026 (2 dias, pendente)'."""

        return (f"{self._inicio:%d/%m/%Y} a {self.fim():%d/%m/%Y} "
                f"({self._dias} dia(s), {self.status.value.lower()})")
