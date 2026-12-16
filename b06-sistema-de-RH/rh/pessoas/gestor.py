"""A classe Gestor: um funcionário que gerencia um setor."""

from __future__ import annotations

from datetime import date

from rh.organizacao.setor import Setor
from rh.pessoas.funcionario import Funcionario


class Gestor(Funcionario):
    """Um funcionário que gerencia um setor e vê a equipe dele.

    Herda tudo do Funcionario e acrescenta o setor gerido. O setor em
    que ele está lotado e o setor que ele gerencia podem ser diferentes.
    """

    def __init__(self, *args, **kwargs):
        """Recebe os mesmos dados do Funcionario e repassa todos.

        *args junta os argumentos posicionais numa tupla, e **kwargs
        junta os nomeados num dicionário. Com eles, o Gestor não precisa
        repetir a lista inteira de parâmetros do Funcionario.
        """

        super().__init__(*args, **kwargs)
        self._setor_gerido: Setor | None = None

    @classmethod
    def a_partir_de(cls, funcionario: Funcionario) -> Gestor:
        """Cria um Gestor com os dados e o histórico de um Funcionario.

        É um construtor alternativo: recebe a classe (cls) em vez de um
        objeto (self). O novo objeto toma o lugar do antigo no setor;
        quem chama precisa trocá-lo também na Empresa (_substituir).
        """

        funcionario._conferir_ativo()
        gestor = cls(funcionario.nome, funcionario.cpf,
                     funcionario.matricula, funcionario.cargo,
                     funcionario.setor, funcionario.salario,
                     funcionario.data_admissao, funcionario.email,
                     funcionario.telefone)
        # O __init__ já colocou o gestor no setor; agora sai o antigo.
        funcionario.setor.remover(funcionario)
        # O histórico continua o mesmo, e não começa do zero.
        gestor._historico = funcionario.historico()
        return gestor

    @property
    def setor_gerido(self) -> Setor | None:
        """O setor que ele gerencia, ou None."""

        return self._setor_gerido

    def papel(self) -> str:
        """Sobrescreve o papel() do Funcionario."""

        return "Gestor"

    def consultar_equipe(self) -> list[Funcionario]:
        """Os funcionários do setor gerido, sem contar o próprio gestor."""

        if self._setor_gerido is None:
            return []
        return [f for f in self._setor_gerido.funcionarios()
                if f is not self]

    def _assumir(self, setor: Setor):
        """Passa a gerenciar o setor, atualizando os dois lados."""

        self._conferir_ativo()
        self._deixar_setor()
        if setor.gestor is not None:
            setor.gestor._deixar_setor()
        setor.gestor = self
        self._setor_gerido = setor

    def _deixar_setor(self):
        """Deixa de gerenciar o setor atual, se houver um."""

        if self._setor_gerido is not None:
            self._setor_gerido.gestor = None
            self._setor_gerido = None

    def _desligar(self, data: date | None = None, por: int | None = None):
        """Desliga como qualquer funcionário e libera o setor gerido.

        Sobrescreve o método do Funcionario, mas chama o original com
        super() para não repetir o que ele já faz.
        """

        super()._desligar(data, por)
        self._deixar_setor()