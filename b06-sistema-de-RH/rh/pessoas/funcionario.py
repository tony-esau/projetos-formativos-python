"""A classe Funcionario: uma pessoa contratada pela empresa."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from rh.beneficios.beneficio import Beneficio, ValeTransporte
from rh.desempenho.avaliacao import Avaliacao
from rh.desempenho.meta import Meta, StatusMeta
from rh.desempenho.treinamento import Treinamento
from rh.excecoes import (AfastamentoInvalido, AvaliacaoInvalida,
                         BeneficioInvalido, CandidaturaInvalida,
                         MetaInvalida,
                         TreinamentoInvalido,
                         FuncionarioDesligado,
                         RegistroDePontoInvalido, SalarioForaDaFaixa,
                         SenhaIncorreta, SolicitacaoNaoEncontrada)
from rh.ferias.controle_ferias import ControleFerias
from rh.ferias.solicitacao_ferias import SolicitacaoFerias
from rh.folha.vinculo import Vinculo, VinculoCLT
from rh.folha.competencia import Competencia
from rh.formatacao import formatar_cpf, formatar_horas, formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.pessoas.pessoa import Pessoa
from rh.ponto.afastamento import Afastamento, TipoAfastamento
from rh.ponto.atestado import Atestado
from rh.ponto.banco_de_horas import BancoDeHoras
from rh.ponto.horas_extras import PagamentoDeHoras
from rh.ponto.registro_ponto import RegistroPonto
from rh.recrutamento.candidatura import Candidatura, EtapaSeletiva
from rh.recrutamento.vaga import Vaga
from rh.senha import conferir_senha, gerar_hash

if TYPE_CHECKING:
    from rh.folha.rescisao import Rescisao

# Política desta empresa: até quantos dias depois do início do
# atestado ele ainda pode ser enviado.
PRAZO_DO_ATESTADO_EM_DIAS = 30

# Tudo o que é da PESSOA, e não do papel dela. Quando alguém é
# promovido, o objeto novo (Gestor, AnalistaRH) recebe estes atributos
# do antigo. Uma lista só evita esquecer algum: na primeira versão, a
# promoção a gestor esquecia a senha.
ESTADO_DA_PESSOA = ("_historico", "_senha", "_ferias", "_ponto", "_vinculo",
                    "_dependentes_ir", "_beneficios", "_atestados",
                    "_afastamentos", "_avaliacoes", "_metas",
                    "_treinamentos", "_avisos_lidos", "_horas_pagas",
                    "_rescisao")

# O contrato de experiência da CLT dura até 90 dias (art. 445): antes
# disso, a pessoa ainda não passa pela avaliação anual.
DIAS_DE_EXPERIENCIA = 90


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
                 *, registrado_por: int | None = None,
                 vinculo: Vinculo | None = None):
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
        # Composição de novo: o vínculo é um objeto que o funcionário
        # tem. Sem nenhum informado, a admissão é pela CLT.
        self._vinculo = vinculo or VinculoCLT()
        # Quantos dependentes a pessoa declarou para o IRRF.
        self._dependentes_ir = 0
        self._beneficios: list[Beneficio] = []
        self._ativo = True
        self._data_desligamento: date | None = None
        # A rescisão, quando o desligamento foi feito com o cálculo.
        self._rescisao: Rescisao | None = None
        self._historico: list[EventoHistorico] = []
        # Só o hash da senha. None quer dizer que ainda não há senha.
        self._senha: dict | None = None
        # Composição: o ponto e as férias nascem com o funcionário. O
        # ponto é controlado a partir do cadastro: uma admissão lançada
        # com data passada não gera faltas antes de existir no sistema.
        self._ponto = BancoDeHoras(max(self._data_admissao, date.today()))
        # O controle de férias recebe um método deste objeto, para
        # contar as faltas de cada período aquisitivo.
        self._ferias = ControleFerias(self._data_admissao,
                                      self._contar_faltas)
        self._atestados: list[Atestado] = []
        self._afastamentos: list[Afastamento] = []
        self._avaliacoes: list[Avaliacao] = []
        self._metas: list[Meta] = []
        self._treinamentos: list[Treinamento] = []
        # As chaves das novidades que a pessoa já viu (Alerta.chave).
        self._avisos_lidos: set[str] = set()
        # Horas do banco que o RH mandou pagar como hora extra.
        self._horas_pagas: list[PagamentoDeHoras] = []

        setor.adicionar(self)
        self._registrar_evento(
            TipoEvento.ADMISSAO,
            f"Admissão como {cargo.nome} no setor {setor.nome}, com salário "
            f"de {formatar_moeda(salario)}",
            self._data_admissao, por=registrado_por)

    @classmethod
    def a_partir_de(cls, funcionario: Funcionario, *antes) -> Funcionario:
        """Cria um objeto de outra classe (o novo papel) para a mesma
        pessoa, com os dados e o histórico dela.

        É um construtor alternativo: recebe a classe (cls) em vez de um
        objeto (self). Como é herdado, Gestor.a_partir_de(f) cria um
        Gestor, e AnalistaRH.a_partir_de(f, empresa) cria um AnalistaRH:
        o mesmo código serve para todos os papéis. 'antes' são os
        argumentos que o novo papel pede antes dos dados de sempre (o
        AnalistaRH pede a empresa).

        O objeto antigo deixa de valer: quem chama precisa trocá-lo na
        Empresa (_substituir).
        """

        funcionario._conferir_ativo()
        novo = cls(*antes, funcionario.nome, funcionario.cpf,
                   funcionario.matricula, funcionario.cargo,
                   funcionario.setor, funcionario.salario,
                   funcionario.data_admissao, funcionario.email,
                   funcionario.telefone)
        # O __init__ colocou o novo no setor; agora sai o antigo.
        funcionario.setor.remover(funcionario)
        # getattr e setattr leem e gravam um atributo pelo NOME, em
        # texto. Assim, um laço copia todos os da lista.
        for atributo in ESTADO_DA_PESSOA:
            setattr(novo, atributo, getattr(funcionario, atributo))
        # As faltas das férias passam a ser contadas pelo objeto novo.
        novo._ferias._trocar_contador(novo._contar_faltas)
        return novo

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
    def vinculo(self) -> Vinculo:
        """O vínculo (CLT, estágio ou PJ). Muda só por _mudar_vinculo."""

        return self._vinculo

    @property
    def dependentes_ir(self) -> int:
        """Os dependentes para o IRRF. Muda só por _definir_dependentes.
        """

        return self._dependentes_ir

    @property
    def ativo(self) -> bool:
        """False depois que o funcionário é desligado."""

        return self._ativo

    @property
    def data_desligamento(self) -> date | None:
        """O dia do desligamento, ou None se ainda está na empresa."""

        return self._data_desligamento

    @property
    def rescisao(self) -> Rescisao | None:
        """A rescisão do desligamento, ou None (ativo, ou desligado sem
        o cálculo)."""

        return self._rescisao

    def _registrar_rescisao(self, rescisao: Rescisao):
        """Guarda a rescisão. Só o AnalistaRH.rescindir chama."""

        self._rescisao = rescisao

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
            f"{self.nome}, matrícula {self.matricula} ({situacao})",
            f"CPF: {formatar_cpf(self.cpf)}",
            f"Cargo: {self.cargo.nome}",
            f"Setor: {self.setor.nome}",
            f"Salário: {formatar_moeda(self.salario)}",
            f"Vínculo: {self.vinculo}",
            f"Admissão: {self.data_admissao:%d/%m/%Y}",
            f"E-mail: {self.email or '-'}",
            f"Telefone: {self.telefone or '-'}",
        ]
        return "\n".join(linhas)

    # ---------------- férias ----------------
    def saldo_ferias(self, hoje: date | None = None) -> int:
        """Dias de férias que ainda podem ser pedidos."""

        return self._ferias.saldo(hoje)

    def periodos_aquisitivos(self, hoje: date | None = None) -> list:
        """Os períodos aquisitivos completos até hoje."""

        self._ferias.atualizar_periodos(hoje or date.today())
        return self._ferias.periodos()

    def solicitacoes_ferias(self) -> list[SolicitacaoFerias]:
        """Todos os pedidos de férias, por data de início."""

        return self._ferias.solicitacoes()

    def em_ferias(self, dia: date | None = None) -> bool:
        """True se há férias aprovadas que incluem o dia."""

        return self._ferias.em_ferias(dia or date.today())

    def solicitar_ferias(self, inicio: date, dias: int,
                         hoje: date | None = None) -> SolicitacaoFerias:
        """Pede férias. O pedido fica pendente até o gestor decidir."""

        self._conferir_ativo()
        solicitacao = self._ferias.solicitar(inicio, dias, hoje)
        self._registrar_evento(TipoEvento.FERIAS,
                               f"Férias pedidas: {solicitacao}",
                               por=self.matricula)
        return solicitacao

    def cancelar_ferias(self, solicitacao: SolicitacaoFerias,
                        hoje: date | None = None):
        """Desiste de um pedido, pendente ou aprovado, que não começou."""

        self._conferir_ativo()
        self._conferir_solicitacao(solicitacao)
        solicitacao.cancelar(self.matricula, hoje)
        self._registrar_evento(TipoEvento.FERIAS,
                               f"Férias canceladas: {solicitacao}",
                               por=self.matricula)

    # ---------------- ponto ----------------
    def bater_ponto(self, quando: datetime | None = None) -> RegistroPonto:
        """Registra a próxima batida: entrada, saída, entrada, saída...
        """

        self._conferir_ativo()
        dia = (quando or datetime.now()).date()
        if self.em_ferias(dia):
            raise RegistroDePontoInvalido(
                f"{self.nome} está de férias em {dia:%d/%m/%Y}.")
        if self.afastado_em(dia):
            raise RegistroDePontoInvalido(
                f"{self.nome} está afastado(a) em {dia:%d/%m/%Y}.")
        return self._ponto.registrar(quando)

    def registros_ponto(self, dia: date | None = None
                        ) -> list[RegistroPonto]:
        """As batidas de um dia (ou todas)."""

        return self._ponto.registros(dia)

    def horas_trabalhadas(self, dia: date) -> timedelta:
        """As horas trabalhadas num dia."""

        return self._ponto.horas_trabalhadas(dia)

    def dispensado(self, dia: date) -> bool:
        """True se a pessoa não precisava trabalhar no dia: férias ou
        afastamento.

        É esta função que o banco de horas recebe para não cobrar
        jornada nesses dias. Quando os afastamentos surgiram, só ela
        mudou: o BancoDeHoras continuou igual.
        """

        return self.em_ferias(dia) or self.afastado_em(dia)

    def faltas(self, inicio: date | None = None,
               fim: date | None = None) -> list[date]:
        """Dias sem batida e sem justificativa, até ontem (padrão)."""

        inicio = inicio or self._ponto.inicio
        fim = self._ultimo_dia_contado(fim)
        return self._ponto.faltas(inicio, fim, self.dispensado)

    def saldo_banco_de_horas(self, fim: date | None = None) -> timedelta:
        """Horas a mais (positivo) ou a menos (negativo), até ontem.

        As horas que viraram pagamento saem do banco: não dá para
        receber por elas e ainda folgar.
        """

        pagas = timedelta(minutes=sum(p.minutos for p in self._horas_pagas))
        return self._ponto.saldo(self._ponto.inicio,
                                 self._ultimo_dia_contado(fim),
                                 self.dispensado) - pagas

    def horas_pagas(self, competencia: Competencia | None = None
                    ) -> list[PagamentoDeHoras]:
        """Os pagamentos de horas, de um mês ou de todos."""

        return [p for p in self._horas_pagas
                if competencia is None or p.competencia == competencia]

    def _pagar_horas(self, pagamento: PagamentoDeHoras):
        """Tira as horas do banco e guarda o pagamento para a folha."""

        self._conferir_ativo()
        if not self._vinculo.PAGA_HORAS_EXTRAS:
            raise RegistroDePontoInvalido(
                f"O vínculo {self._vinculo} não tem hora extra paga.")
        if pagamento.minutos <= 0:
            raise RegistroDePontoInvalido("Informe quantas horas pagar.")
        saldo = self.saldo_banco_de_horas()
        if timedelta(minutes=pagamento.minutos) > saldo:
            raise RegistroDePontoInvalido(
                f"O banco de {self.nome} tem só "
                f"{formatar_horas(max(saldo, timedelta(0)))}.")
        self._horas_pagas.append(pagamento)
        self._registrar_evento(
            TipoEvento.PONTO,
            f"{pagamento.descricao()} na folha de {pagamento.competencia}",
            pagamento.registrado_em, pagamento.registrado_por)

    def _ultimo_dia_contado(self, fim: date | None) -> date:
        """O dia pedido, sem passar de ontem nem do desligamento.

        Hoje não conta, porque o dia ainda não acabou. Dias futuros
        também não: não dá para faltar num dia que não chegou.
        """

        ontem = date.today() - timedelta(days=1)
        fim = min(fim or ontem, ontem)
        if self._data_desligamento:
            fim = min(fim, self._data_desligamento)
        return fim

    def _contar_faltas(self, inicio: date, fim: date) -> int:
        """Quantas faltas houve entre dois dias (para as férias)."""

        return len(self.faltas(inicio, fim))

    def _lancar_batida(self, quando: datetime,
                       por: int | None = None) -> RegistroPonto:
        """Uma batida lançada pelo RH, com hora passada, e registrada no
        histórico. Serve para fechar uma entrada que ficou sem saída.
        """

        registro = self.bater_ponto(quando)
        self._registrar_evento(TipoEvento.PONTO,
                               f"Batida lançada pelo RH: {registro} de "
                               f"{quando:%d/%m/%Y}", por=por)
        return registro

    def _justificar_falta(self, dia: date, motivo: str,
                          por: int | None = None):
        """Justifica uma falta e registra no histórico."""

        self._ponto.justificar_falta(dia, motivo)
        self._registrar_evento(TipoEvento.PONTO,
                               f"Falta de {dia:%d/%m/%Y} justificada: "
                               f"{motivo.strip()}", por=por)

    # ---------------- atestados e afastamentos ----------------
    def atestados(self) -> list[Atestado]:
        """Os atestados enviados, do mais antigo ao mais novo."""

        return list(self._atestados)

    def afastamentos(self) -> list[Afastamento]:
        """Os afastamentos, por data de início."""

        return sorted(self._afastamentos, key=lambda a: a.inicio)

    def afastado_em(self, dia: date | None = None) -> bool:
        """True se há um afastamento que inclui o dia."""

        dia = dia or date.today()
        return any(a.inclui(dia) for a in self._afastamentos)

    def enviar_atestado(self, inicio: date, dias: int, arquivo: str,
                        hoje: date | None = None) -> Atestado:
        """Envia um atestado. Ele fica pendente até o RH validar."""

        self._conferir_ativo()
        hoje = hoje or date.today()
        if dias < 1:
            raise AfastamentoInvalido("O atestado cobre pelo menos 1 dia.")
        if inicio > hoje:
            raise AfastamentoInvalido(
                "O atestado não pode começar depois de hoje.")
        if (hoje - inicio).days > PRAZO_DO_ATESTADO_EM_DIAS:
            raise AfastamentoInvalido(
                f"O atestado precisa ser enviado em até "
                f"{PRAZO_DO_ATESTADO_EM_DIAS} dias.")
        if not arquivo or not arquivo.strip():
            raise AfastamentoInvalido("Informe o arquivo do atestado.")
        atestado = Atestado(inicio, dias, arquivo.strip(), hoje)
        self._atestados.append(atestado)
        self._registrar_evento(TipoEvento.ATESTADO,
                               f"Atestado enviado: {atestado}",
                               por=self.matricula)
        return atestado

    def _conferir_atestado(self, atestado: Atestado):
        """Levanta SolicitacaoNaoEncontrada se o atestado não é dele."""

        if atestado not in self._atestados:
            raise SolicitacaoNaoEncontrada(
                f"Este atestado não é de {self.nome}.")

    def _afastar(self, tipo: TipoAfastamento, inicio: date, fim: date,
                 atestado: Atestado | None = None,
                 por: int | None = None) -> Afastamento:
        """Cria um afastamento, se ele não se cruzar com outro."""

        self._conferir_ativo()
        # Criar o objeto já valida as datas (no __post_init__).
        afastamento = Afastamento(tipo, inicio, fim, atestado, por)
        self._conferir_datas_livres(inicio, fim)
        self._afastamentos.append(afastamento)
        self._registrar_evento(TipoEvento.AFASTAMENTO,
                               f"Afastamento: {afastamento}", por=por)
        return afastamento

    def _restaurar_afastamentos(self, atestados: list[Atestado],
                                afastamentos: list[Afastamento]):
        """Devolve os atestados e afastamentos gravados. Só o
        armazenamento usa.
        """

        self._atestados = list(atestados)
        self._afastamentos = list(afastamentos)

    def _conferir_datas_livres(self, inicio: date, fim: date):
        """Levanta AfastamentoInvalido se as datas se cruzam com um
        afastamento que já existe.
        """

        for outro in self._afastamentos:
            if outro.sobrepoe(inicio, fim):
                raise AfastamentoInvalido(
                    f"Estas datas se cruzam com o afastamento {outro}.")

    def _decidir_atestado(self, atestado: Atestado, aprovar: bool,
                          tipo: TipoAfastamento = TipoAfastamento.DOENCA,
                          motivo: str | None = None,
                          por: int | None = None) -> Afastamento | None:
        """Valida (vira afastamento) ou recusa um atestado.

        Na validação, o afastamento é conferido ANTES de o status do
        atestado mudar: se as datas se cruzarem, nada muda.
        """

        self._conferir_ativo()
        self._conferir_atestado(atestado)
        if not aprovar:
            atestado.recusar(motivo, por)
            self._registrar_evento(
                TipoEvento.ATESTADO,
                f"Atestado recusado: {atestado}. Motivo: "
                f"{atestado.motivo_recusa}", por=por)
            return None
        self._conferir_datas_livres(atestado.inicio, atestado.fim())
        atestado.aprovar(por)
        self._registrar_evento(TipoEvento.ATESTADO,
                               f"Atestado validado: {atestado}", por=por)
        return self._afastar(tipo, atestado.inicio, atestado.fim(),
                             atestado, por)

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

    def _conferir_solicitacao(self, solicitacao: SolicitacaoFerias):
        """Levanta SolicitacaoNaoEncontrada se o pedido não é deste
        funcionário.
        """

        # 'in' numa lista compara com ==, que nestas classes é 'is'.
        if solicitacao not in self._ferias.solicitacoes():
            raise SolicitacaoNaoEncontrada(
                f"Este pedido de férias não é de {self.nome}.")

    def _decidir_ferias(self, solicitacao: SolicitacaoFerias,
                        aprovar: bool, motivo: str | None = None,
                        por: int | None = None):
        """Aprova ou recusa um pedido. Quem decide confere a permissão.
        """

        self._conferir_ativo()
        self._conferir_solicitacao(solicitacao)
        if aprovar:
            solicitacao.aprovar(por)
            descricao = f"Férias aprovadas: {solicitacao}"
        else:
            solicitacao.recusar(motivo, por)
            descricao = (f"Férias recusadas: {solicitacao}. Motivo: "
                         f"{solicitacao.motivo_recusa}")
        self._registrar_evento(TipoEvento.FERIAS, descricao, por=por)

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

    def _mudar_vinculo(self, vinculo: Vinculo, por: int | None = None):
        """Troca o vínculo, se for diferente do atual, e registra."""

        self._conferir_ativo()
        if vinculo == self._vinculo:
            return
        if not isinstance(vinculo, VinculoCLT) and any(
                isinstance(b, ValeTransporte) for b in self._beneficios):
            raise BeneficioInvalido(
                "Retire o vale-transporte antes de sair da CLT.")
        anterior = self._vinculo
        self._vinculo = vinculo
        self._registrar_evento(TipoEvento.VINCULO,
                               f"Vínculo de {anterior} para {vinculo}",
                               por=por)

    def beneficios(self) -> list[Beneficio]:
        """Os benefícios que a pessoa recebe."""

        return list(self._beneficios)

    def _conceder_beneficio(self, beneficio: Beneficio,
                            por: int | None = None):
        """Acrescenta um benefício, se ele ainda não existir."""

        self._conferir_ativo()
        if any(b.nome == beneficio.nome for b in self._beneficios):
            raise BeneficioInvalido(
                f"{self.nome} já recebe {beneficio.nome}.")
        if isinstance(beneficio, ValeTransporte) and \
                not isinstance(self._vinculo, VinculoCLT):
            raise BeneficioInvalido(
                "O vale-transporte com desconto de 6% é só para CLT.")
        self._beneficios.append(beneficio)
        self._registrar_evento(TipoEvento.BENEFICIO,
                               f"Benefício concedido: {beneficio}", por=por)

    def _retirar_beneficio(self, nome: str, por: int | None = None):
        """Tira o benefício com esse nome."""

        self._conferir_ativo()
        beneficio = next((b for b in self._beneficios if b.nome == nome),
                         None)
        if beneficio is None:
            raise BeneficioInvalido(f"{self.nome} não recebe {nome}.")
        self._beneficios.remove(beneficio)
        self._registrar_evento(TipoEvento.BENEFICIO,
                               f"Benefício retirado: {beneficio}", por=por)

    def _definir_dependentes(self, quantidade: int, por: int | None = None):
        """Troca a quantidade de dependentes do IRRF e registra."""

        self._conferir_ativo()
        if quantidade < 0:
            raise ValueError("A quantidade de dependentes não é negativa.")
        if quantidade == self._dependentes_ir:
            return
        anterior = self._dependentes_ir
        self._dependentes_ir = quantidade
        self._registrar_evento(TipoEvento.DEPENDENTES,
                               f"Dependentes para o IRRF: de {anterior} "
                               f"para {quantidade}", por=por)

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

    # ---------------- desempenho ----------------
    def avaliacoes(self) -> list[Avaliacao]:
        """As avaliações recebidas, da mais antiga para a mais nova."""

        return sorted(self._avaliacoes, key=lambda a: a.data)

    def avaliacao_do_ano(self, ano: int) -> Avaliacao | None:
        """A avaliação de um ano, ou None se ainda não houve."""

        return next((a for a in self._avaliacoes if a.ano == ano), None)

    def metas(self) -> list[Meta]:
        """Todas as metas, pela ordem do prazo."""

        return sorted(self._metas, key=lambda m: m.prazo)

    def metas_em_andamento(self) -> list[Meta]:
        """Só as metas que ainda não foram concluídas."""

        return [m for m in self.metas()
                if m.status is StatusMeta.EM_ANDAMENTO]

    def treinamentos(self) -> list[Treinamento]:
        """Os treinamentos concluídos, do mais antigo ao mais novo."""

        return sorted(self._treinamentos, key=lambda t: t.concluido_em)

    def horas_de_treinamento(self, ano: int | None = None) -> int:
        """O total de horas, de um ano ou de todos."""

        return sum(t.carga_horaria for t in self._treinamentos
                   if ano is None or t.concluido_em.year == ano)

    def _receber_avaliacao(self, avaliacao: Avaliacao):
        """Guarda a avaliação. Quem avalia é um líder (rh.pessoas.lider).
        """

        self._conferir_ativo()
        dias = (avaliacao.data - self._data_admissao).days
        if dias < DIAS_DE_EXPERIENCIA:
            raise AvaliacaoInvalida(
                f"{self.nome} ainda está no período de experiência "
                f"({DIAS_DE_EXPERIENCIA} dias depois da admissão).")
        if self.avaliacao_do_ano(avaliacao.ano) is not None:
            raise AvaliacaoInvalida(
                f"{self.nome} já foi avaliado(a) em {avaliacao.ano}.")
        self._avaliacoes.append(avaliacao)
        # O comentário fica na avaliação, e não no histórico: o
        # histórico registra que houve a avaliação e a nota.
        self._registrar_evento(TipoEvento.AVALIACAO,
                               f"Avaliação de {avaliacao.ano}: nota "
                               f"{avaliacao.nota.value} "
                               f"({avaliacao.nota.descricao.lower()})",
                               avaliacao.data, avaliacao.avaliador)

    def _receber_meta(self, meta: Meta):
        """Guarda uma meta nova."""

        self._conferir_ativo()
        self._metas.append(meta)
        self._registrar_evento(TipoEvento.META, f"Meta definida: {meta}",
                               meta.criada_em, meta.definida_por)

    def _concluir_meta(self, meta: Meta, atingida: bool, hoje: date,
                       por: int | None = None):
        """Conclui uma meta desta pessoa."""

        if not any(m is meta for m in self._metas):
            raise MetaInvalida(f"Essa meta não é de {self.nome}.")
        meta.concluir(atingida, hoje, por)
        self._registrar_evento(TipoEvento.META,
                               f"Meta concluída: {meta}", hoje, por)

    def _registrar_treinamento(self, treinamento: Treinamento):
        """Guarda um treinamento concluído."""

        self._conferir_ativo()
        if treinamento.concluido_em < self._data_admissao:
            raise TreinamentoInvalido(
                "O treinamento é de antes da admissão.")
        self._treinamentos.append(treinamento)
        self._registrar_evento(TipoEvento.TREINAMENTO,
                               f"Treinamento: {treinamento}",
                               treinamento.concluido_em,
                               treinamento.registrado_por)

    # ---------------- avisos ----------------
    def avisos_lidos(self) -> set[str]:
        """As chaves das novidades já vistas."""

        return set(self._avisos_lidos)

    def marcar_como_lidos(self, chaves: set[str]):
        """Guarda as novidades que a pessoa acabou de ver."""

        # |= junta os dois conjuntos (união), sem repetir.
        self._avisos_lidos |= set(chaves)

    def esquecer_avisos_antigos(self, chaves_atuais: set[str]):
        """Fica só com as lidas que ainda estão nos avisos.

        Uma novidade dura uma semana; depois, a chave dela não serve
        para mais nada. &= é a interseção: o que está nos dois. Assim,
        o conjunto não cresce para sempre.
        """

        self._avisos_lidos &= set(chaves_atuais)

    # ---------------- candidaturas internas ----------------
    def candidatar(self, vaga: Vaga, hoje: date | None = None
                   ) -> Candidatura:
        """Concorre a uma vaga aberta (interna ou não)."""

        self._conferir_ativo()
        if vaga.cargo is self._cargo and vaga.setor is self._setor:
            raise CandidaturaInvalida(
                "Você já ocupa esse cargo nesse setor.")
        candidatura = Candidatura(self, hoje or date.today(),
                                  self._matricula)
        vaga.receber(candidatura)
        self._registrar_evento(TipoEvento.CANDIDATURA,
                               f"Candidatura à vaga {vaga.codigo} "
                               f"({vaga.cargo.nome}, {vaga.setor.nome})",
                               candidatura.data_inscricao, self._matricula)
        return candidatura

    def desistir(self, candidatura: Candidatura,
                 hoje: date | None = None):
        """Desiste de uma candidatura própria."""

        if candidatura.candidato is not self:
            raise CandidaturaInvalida("Essa candidatura não é sua.")
        candidatura.avancar(EtapaSeletiva.DESISTIU, "Desistência",
                            self._matricula, hoje)
        self._registrar_evento(TipoEvento.CANDIDATURA,
                               f"Desistência da vaga "
                               f"{candidatura.vaga.codigo}",
                               hoje, self._matricula)

    def _restaurar(self, salario: Decimal, historico: list[EventoHistorico],
                   data_desligamento: date | None, senha: dict | None,
                   dependentes_ir: int = 0,
                   beneficios: list[Beneficio] | None = None,
                   avaliacoes: list[Avaliacao] | None = None,
                   metas: list[Meta] | None = None,
                   treinamentos: list[Treinamento] | None = None,
                   horas_pagas: list[PagamentoDeHoras] | None = None):
        """Devolve o estado gravado num arquivo. Só o armazenamento usa.

        O construtor faz uma admissão nova: confere o salário com a
        faixa de HOJE e cria um evento de admissão. Ao carregar, o
        salário, o histórico e a situação gravados substituem esses.
        """

        self._salario = Decimal(salario)
        self._historico = list(historico)
        self._senha = senha
        self._dependentes_ir = dependentes_ir
        self._beneficios = list(beneficios or [])
        self._avaliacoes = list(avaliacoes or [])
        self._metas = list(metas or [])
        self._treinamentos = list(treinamentos or [])
        self._horas_pagas = list(horas_pagas or [])
        if data_desligamento is not None:
            self._ativo = False
            self._data_desligamento = data_desligamento
            self._setor.remover(self)

    def _desligar(self, data: date | None = None, por: int | None = None):
        """Desliga o funcionário, sem apagar os dados nem o histórico."""

        self._conferir_ativo()
        data = data or date.today()
        # Férias que ainda não começaram deixam de valer.
        for solicitacao in self._ferias.solicitacoes():
            if solicitacao.ativa and solicitacao.inicio > data:
                solicitacao.cancelar(por, hoje=data)
                self._registrar_evento(
                    TipoEvento.FERIAS,
                    f"Férias canceladas pelo desligamento: {solicitacao}",
                    data, por)
        self._ativo = False
        self._data_desligamento = data
        self._setor.remover(self)
        self._registrar_evento(TipoEvento.DESLIGAMENTO,
                               f"Desligamento do setor {self._setor.nome}",
                               data, por)
