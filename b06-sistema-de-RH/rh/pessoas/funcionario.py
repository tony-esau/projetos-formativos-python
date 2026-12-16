"""A classe Funcionario: uma pessoa contratada pela empresa."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from rh.excecoes import (FuncionarioDesligado, SalarioForaDaFaixa,
                         SenhaIncorreta)
from rh.formatacao import formatar_cpf, formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.pessoas.pessoa import Pessoa
from rh.senha import conferir_senha, gerar_hash


class Funcionario(Pessoa):
    """Uma pessoa contratada, com matrícula, cargo, setor e salário.

    Cargo, setor e desligamento só mudam pelos métodos protegidos
    (_mudar_cargo, _mudar_setor, _desligar), que o AnalistaRH chama.
    Toda mudança fica registrada no histórico.
    """

    def __init__(self, nome: str, cpf: str, matricula: int, cargo: Cargo,
                 setor: Setor, salario: Decimal,
                 data_admissao: date | None = None,
                 email: str | None = None, telefone: str | None = None,
                 *, registrado_por: int | None = None):
        """Admite o funcionário, colocando-o no setor e no histórico.

        O * antes de registrado_por obriga a passá-lo pelo nome
        (registrado_por=2), e nunca pela posição. Assim ele não se
        confunde com os outros parâmetros opcionais.
        """

        # super() chama o __init__ da classe mãe, a Pessoa, que cuida do
        # nome, do CPF, do e-mail e do telefone.
        super().__init__(nome, cpf, email, telefone)

        salario = Decimal(salario)
        if not cargo.aceita_salario(salario):
            raise SalarioForaDaFaixa(
                f"{formatar_moeda(salario)} está fora da faixa de {cargo}")

        self._matricula = matricula
        self._data_admissao = data_admissao or date.today()
        self._cargo = cargo
        self._setor = setor
        self._salario = salario
        self._ativo = True
        self._data_desligamento: date | None = None
        self._historico: list[EventoHistorico] = []
        # Só o hash da senha. None quer dizer que ainda não há senha.
        self._senha: dict | None = None

        setor.adicionar(self)
        self._registrar_evento(
            TipoEvento.ADMISSAO,
            f"Admissão como {cargo.nome} no setor {setor.nome}, com salário "
            f"de {formatar_moeda(salario)}",
            self._data_admissao, por=registrado_por)

    # ---------------- só leitura ----------------
    @property
    def matricula(self) -> int:
        """O número único do funcionário na empresa."""

        return self._matricula

    @property
    def data_admissao(self) -> date:
        """O dia em que o funcionário foi admitido."""

        return self._data_admissao

    @property
    def cargo(self) -> Cargo:
        """O cargo atual. Muda só por _mudar_cargo."""

        return self._cargo

    @property
    def setor(self) -> Setor:
        """O setor atual. Muda só por _mudar_setor."""

        return self._setor

    @property
    def ativo(self) -> bool:
        """False depois que o funcionário é desligado."""

        return self._ativo

    @property
    def data_desligamento(self) -> date | None:
        """O dia do desligamento, ou None se ainda está na empresa."""

        return self._data_desligamento

    # ---------------- salário: validado e registrado ----------------
    @property
    def salario(self) -> Decimal:
        """O salário atual."""

        return self._salario

    @salario.setter
    def salario(self, valor: Decimal):
        """Troca o salário, se couber na faixa do cargo, e registra."""

        self._reajustar(valor)

    def _reajustar(self, valor: Decimal, por: int | None = None):
        """O reajuste em si. O RH chama este, para informar quem fez."""

        self._conferir_ativo()
        valor = Decimal(valor)
        if not self.cargo.aceita_salario(valor):
            raise SalarioForaDaFaixa(
                f"{formatar_moeda(valor)} está fora da faixa de {self.cargo}")
        anterior = self._salario
        self._salario = valor
        self._registrar_evento(
            TipoEvento.REAJUSTE,
            f"Salário de {formatar_moeda(anterior)} para "
            f"{formatar_moeda(valor)}", por=por)

    # ---------------- métodos públicos ----------------
    def papel(self) -> str:
        """O papel no sistema. Implementa o método abstrato da Pessoa."""

        return "Funcionário"

    def tempo_de_casa(self, hoje: date | None = None) -> int:
        """Anos completos desde a admissão (ou até o desligamento)."""

        fim = self._data_desligamento or hoje or date.today()
        inicio = self._data_admissao
        anos = fim.year - inicio.year
        # Se o aniversário de admissão ainda não chegou no ano, tira um.
        if (fim.month, fim.day) < (inicio.month, inicio.day):
            anos -= 1
        return anos

    def historico(self) -> list[EventoHistorico]:
        """Uma cópia do histórico, do evento mais antigo ao mais novo."""

        return list(self._historico)

    def resumo(self) -> str:
        """Os dados do funcionário em várias linhas, para mostrar na tela."""

        situacao = ("ativo" if self.ativo else
                    f"desligado em {self.data_desligamento:%d/%m/%Y}")
        linhas = [
            f"{self.nome} · matrícula {self.matricula} · {situacao}",
            f"CPF: {formatar_cpf(self.cpf)}",
            f"Cargo: {self.cargo.nome} · Setor: {self.setor.nome}",
            f"Salário: {formatar_moeda(self.salario)}",
            f"Admissão: {self.data_admissao:%d/%m/%Y}",
            f"E-mail: {self.email or '-'} · Telefone: {self.telefone or '-'}",
        ]
        return "\n".join(linhas)

    # ---------------- senha ----------------
    @property
    def tem_senha(self) -> bool:
        """False até o primeiro acesso, ou depois que o RH redefine."""

        return self._senha is not None

    def confere_senha(self, senha: str) -> bool:
        """True se a senha digitada é a senha do funcionário."""

        return self.tem_senha and conferir_senha(senha, self._senha)

    def definir_senha(self, nova: str, atual: str | None = None):
        """Cria a senha (primeiro acesso) ou troca a que já existe.

        Para trocar, é preciso informar a senha atual.
        """

        self._conferir_ativo()
        if self.tem_senha and not self.confere_senha(atual or ""):
            raise SenhaIncorreta("A senha atual não confere.")
        acao = "trocada" if self.tem_senha else "criada"
        self._senha = gerar_hash(nova)
        # A senha nunca entra na descrição: só o fato de que mudou.
        self._registrar_evento(TipoEvento.SENHA, f"Senha {acao}",
                               por=self.matricula)

    def atualizar_contato(self, email: str | None = None,
                          telefone: str | None = None):
        """Atualiza o contato (como na Pessoa) e registra o que mudou.

        Só os nomes dos campos entram no histórico, sem os valores: o
        registro precisa provar que houve a mudança, e não espalhar
        dados pessoais por mais lugares.
        """

        antes = (self.email, self.telefone)
        super().atualizar_contato(email, telefone)
        mudou = [campo for campo, velho, novo in
                 (("e-mail", antes[0], self.email),
                  ("telefone", antes[1], self.telefone))
                 if velho != novo]
        if mudou:
            self._registrar_evento(
                TipoEvento.CONTATO,
                f"Contato atualizado: {' e '.join(mudou)}",
                por=self.matricula)

    # ---------------- métodos protegidos (usados pelo RH) ----------------
    def _registrar_evento(self, tipo: TipoEvento, descricao: str,
                          data: date | None = None, por: int | None = None):
        """Acrescenta um evento ao histórico, com quem fez a mudança."""

        self._historico.append(
            EventoHistorico(data or date.today(), tipo, descricao,
                            registrado_por=por))

    def _conferir_ativo(self):
        """Levanta FuncionarioDesligado se ele já saiu da empresa."""

        if not self._ativo:
            raise FuncionarioDesligado(f"{self.nome} já foi desligado(a)")

    def _mudar_cargo(self, cargo: Cargo, salario: Decimal | None = None,
                     por: int | None = None):
        """Troca o cargo e, se informado, o salário.

        O salário final precisa caber na faixa do novo cargo.
        """

        self._conferir_ativo()
        novo_salario = self._salario if salario is None else Decimal(salario)
        if not cargo.aceita_salario(novo_salario):
            raise SalarioForaDaFaixa(
                f"{formatar_moeda(novo_salario)} está fora da faixa de "
                f"{cargo}")
        anterior = self._cargo
        self._cargo = cargo
        self._salario = novo_salario
        self._registrar_evento(
            TipoEvento.MUDANCA_DE_CARGO,
            f"De {anterior.nome} para {cargo.nome}, com salário de "
            f"{formatar_moeda(novo_salario)}", por=por)

    def _mudar_setor(self, setor: Setor, por: int | None = None):
        """Transfere para outro setor, atualizando os dois setores."""

        self._conferir_ativo()
        anterior = self._setor
        anterior.remover(self)
        setor.adicionar(self)
        self._setor = setor
        self._registrar_evento(
            TipoEvento.TRANSFERENCIA,
            f"Do setor {anterior.nome} para o setor {setor.nome}", por=por)

    def _apagar_senha(self, por: int | None = None):
        """Apaga a senha: no próximo acesso, a pessoa cria outra."""

        self._senha = None
        self._registrar_evento(TipoEvento.SENHA, "Senha apagada pelo RH",
                               por=por)

    def _restaurar(self, salario: Decimal, historico: list[EventoHistorico],
                   data_desligamento: date | None, senha: dict | None):
        """Devolve o estado gravado num arquivo. Só o armazenamento usa.

        O construtor faz uma admissão nova: confere o salário com a
        faixa de HOJE e cria um evento de admissão. Ao carregar, o
        salário, o histórico e a situação gravados substituem esses.
        """

        self._salario = Decimal(salario)
        self._historico = list(historico)
        self._senha = senha
        if data_desligamento is not None:
            self._ativo = False
            self._data_desligamento = data_desligamento
            self._setor.remover(self)

    def _desligar(self, data: date | None = None, por: int | None = None):
        """Desliga o funcionário, sem apagar os dados nem o histórico."""

        self._conferir_ativo()
        data = data or date.today()
        self._ativo = False
        self._data_desligamento = data
        self._setor.remover(self)
        self._registrar_evento(TipoEvento.DESLIGAMENTO,
                               f"Desligamento do setor {self._setor.nome}",
                               data, por)