"""A classe GerenteRH: o analista de RH que também decide."""

from __future__ import annotations

from decimal import Decimal

from rh.excecoes import PapelInvalido, SalarioForaDaFaixa
from rh.formatacao import formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor


class GerenteRH(AnalistaRH):
    """Faz tudo o que o AnalistaRH faz e mais as decisões de gerência.

    Como herda de AnalistaRH, que herda de Funcionario, um GerenteRH
    também é um AnalistaRH, um Funcionario e uma Pessoa.
    """

    def papel(self) -> str:
        """Sobrescreve o papel() do AnalistaRH."""

        return "Gerente de RH"

    def promover_a_gestor(self, funcionario: Funcionario,
                          setor: Setor) -> Gestor:
        """Promove um funcionário comum a gestor do setor.

        Devolve o novo objeto Gestor; o objeto antigo deixa de valer.
        """

        # type() pega a classe exata. isinstance() aceitaria também um
        # AnalistaRH, que perderia o papel de RH ao virar Gestor.
        if type(funcionario) is not Funcionario:
            raise PapelInvalido(f"{funcionario} não é um funcionário comum")
        self._empresa.conferir_funcionario(funcionario)
        self._empresa.conferir_setor(setor)

        anterior = setor.gestor
        gestor = Gestor.a_partir_de(funcionario)
        self._empresa._substituir(funcionario, gestor)
        gestor._assumir(setor)
        gestor._registrar_evento(TipoEvento.PROMOCAO,
                                 f"Promoção a gestor(a) do setor "
                                 f"{setor.nome}", por=self.matricula)
        self._registrar_gestao(setor, gestor, anterior, "promoção")
        return gestor

    def definir_gestor(self, setor: Setor, gestor: Gestor):
        """Põe um gestor já existente à frente de um setor."""

        if not isinstance(gestor, Gestor):
            raise PapelInvalido(f"{gestor} não é gestor(a)")
        self._empresa.conferir_funcionario(gestor)
        self._empresa.conferir_setor(setor)
        anterior = setor.gestor
        gestor._assumir(setor)
        self._registrar_gestao(setor, gestor, anterior, "definição")

    def _registrar_gestao(self, setor: Setor, gestor: Gestor,
                          anterior: Gestor | None, motivo: str):
        """Registra na empresa quem passou a gerenciar o setor."""

        troca = f", no lugar de {anterior.nome}" if anterior else ""
        self._empresa.registrar_evento(
            TipoEvento.GESTAO_DE_SETOR,
            f"{gestor.nome} passou a gerenciar o setor {setor.nome}"
            f"{troca} ({motivo})", self.matricula)

    def definir_faixa_salarial(self, cargo: Cargo, minimo: Decimal,
                               maximo: Decimal):
        """Troca a faixa do cargo, se todos os salários atuais couberem.

        Confere tudo antes: se um funcionário ficasse fora da nova
        faixa, nada muda.
        """

        self._empresa.conferir_cargo(cargo)
        minimo, maximo = Cargo.conferir_faixa(minimo, maximo)
        for funcionario in self._empresa.funcionarios_ativos():
            if (funcionario.cargo is cargo
                    and not minimo <= funcionario.salario <= maximo):
                raise SalarioForaDaFaixa(
                    f"O salário de {funcionario.nome} "
                    f"({formatar_moeda(funcionario.salario)}) ficaria "
                    f"fora da nova faixa")
        antes = (f"{formatar_moeda(cargo.salario_minimo)} a "
                 f"{formatar_moeda(cargo.salario_maximo)}")
        cargo.definir_faixa(minimo, maximo)
        self._empresa.registrar_evento(
            TipoEvento.FAIXA_SALARIAL,
            f"Cargo {cargo.nome}: faixa de {antes} para "
            f"{formatar_moeda(minimo)} a {formatar_moeda(maximo)}",
            self.matricula)