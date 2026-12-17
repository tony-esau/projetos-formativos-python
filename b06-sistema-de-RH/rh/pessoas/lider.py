"""Lider: o que o Gestor e o GerenteRH fazem do mesmo jeito.

O Gestor avalia a equipe dele, e o GerenteRH avalia quem não tem
gestor (e os próprios gestores). As regras de avaliar e de definir
metas são iguais; só muda QUEM cada um pode avaliar.

Lider é um mixin: uma classe pequena, que não é usada sozinha e serve
para ser herdada junto com outra. O Gestor herda de Funcionario E de
Lider (herança múltipla). O Python procura os métodos na ordem
mostrada por Gestor.__mro__: primeiro Gestor, depois Funcionario,
Pessoa e por fim Lider.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING

from rh.desempenho.avaliacao import Avaliacao
from rh.desempenho.meta import Meta

if TYPE_CHECKING:
    from rh.pessoas.funcionario import Funcionario


class Lider(ABC):
    """Avaliar, definir metas e concluí-las.

    Quem herda precisa dizer quem são os liderados (liderados) e
    conferir se uma pessoa é um deles (_conferir_liderado). O mixin usa
    self.matricula, que vem da outra classe mãe, o Funcionario.
    """

    @abstractmethod
    def liderados(self) -> list[Funcionario]:
        """As pessoas que este líder avalia."""

    @abstractmethod
    def _conferir_liderado(self, funcionario: Funcionario):
        """Levanta PapelInvalido se a pessoa não é liderada por ele."""

    def avaliar(self, funcionario: Funcionario, nota: int,
                comentario: str = "",
                hoje: date | None = None) -> Avaliacao:
        """Dá a nota do ano (1 a 5) a um liderado."""

        self._conferir_liderado(funcionario)
        avaliacao = Avaliacao(hoje or date.today(), nota, self.matricula,
                              comentario)
        funcionario._receber_avaliacao(avaliacao)
        return avaliacao

    def definir_meta(self, funcionario: Funcionario, descricao: str,
                     prazo: date, hoje: date | None = None) -> Meta:
        """Combina uma meta com um liderado."""

        self._conferir_liderado(funcionario)
        meta = Meta(descricao, prazo, hoje or date.today(), self.matricula)
        funcionario._receber_meta(meta)
        return meta

    def concluir_meta(self, funcionario: Funcionario, meta: Meta,
                      atingida: bool, hoje: date | None = None):
        """Fecha a meta de um liderado como atingida ou não."""

        self._conferir_liderado(funcionario)
        funcionario._concluir_meta(meta, atingida, hoje or date.today(),
                                   self.matricula)

    def metas_dos_liderados(self) -> list[tuple[Funcionario, Meta]]:
        """As metas em andamento dos liderados, pelo prazo."""

        pares = [(f, m) for f in self.liderados()
                 for m in f.metas_em_andamento()]
        return sorted(pares, key=lambda par: par[1].prazo)

    def sem_avaliacao(self, ano: int) -> list[Funcionario]:
        """Liderados que ainda não foram avaliados no ano."""

        return [f for f in self.liderados()
                if f.avaliacao_do_ano(ano) is None]
