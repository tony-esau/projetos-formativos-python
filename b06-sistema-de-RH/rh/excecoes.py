"""Exceções do sistema de RH.

Todas herdam de ErroRH. Assim, um único except ErroRH captura qualquer
erro de regra do sistema, sem engolir erros de programação, como um
TypeError.
"""


class ErroRH(Exception):
    """Erro base do sistema de RH."""


class CpfInvalido(ErroRH):
    """O CPF não tem 11 dígitos ou os dígitos verificadores não batem."""


class EmailInvalido(ErroRH):
    """O e-mail não está num formato válido."""


class TelefoneInvalido(ErroRH):
    """O telefone não está num formato válido."""


class CpfDuplicado(ErroRH):
    """Já existe uma pessoa cadastrada com esse CPF."""


class FaixaSalarialInvalida(ErroRH):
    """O mínimo da faixa salarial é maior que o máximo, ou não é positivo."""


class SalarioForaDaFaixa(ErroRH):
    """O salário está fora da faixa salarial do cargo."""


class FuncionarioDesligado(ErroRH):
    """A ação não vale para um funcionário que já foi desligado."""


class FuncionarioNaoEncontrado(ErroRH):
    """Nenhum funcionário tem a matrícula ou o CPF procurado."""


class MatriculaDuplicada(ErroRH):
    """Já existe um funcionário cadastrado com essa matrícula."""


class NomeDuplicado(ErroRH):
    """Já existe um setor ou um cargo cadastrado com esse nome."""


class SetorNaoEncontrado(ErroRH):
    """Nenhum setor cadastrado tem o nome procurado."""


class CargoNaoEncontrado(ErroRH):
    """Nenhum cargo cadastrado tem o nome procurado."""


class PapelInvalido(ErroRH):
    """O funcionário não tem o papel que a ação exige (ex.: ser gestor)."""


class SenhaInvalida(ErroRH):
    """A senha nova não segue as regras (por exemplo, é curta demais)."""


class SenhaIncorreta(ErroRH):
    """A senha digitada não confere com a senha guardada."""


class ArquivoInvalido(ErroRH):
    """O arquivo de dados está corrompido ou num formato desconhecido."""


class TransicaoDeStatusInvalida(ErroRH):
    """A solicitação não pode ir do status atual para o pedido."""


class SolicitacaoNaoEncontrada(ErroRH):
    """A solicitação não pertence ao funcionário informado."""


class FeriasSemSaldo(ErroRH):
    """Não há dias de férias suficientes para o pedido."""


class PeriodoDeFeriasInvalido(ErroRH):
    """As datas ou a divisão das férias não seguem as regras."""


class RegistroDePontoInvalido(ErroRH):
    """O registro de ponto quebra a ordem ou cai num dia sem trabalho."""


class AfastamentoInvalido(ErroRH):
    """As datas do atestado ou do afastamento não seguem as regras."""


class TabelaFiscalNaoEncontrada(ErroRH):
    """Não há tabela de INSS e IRRF para o ano pedido."""


class FolhaJaAprovada(ErroRH):
    """A folha do mês já foi aprovada e não pode mais ser recalculada."""


class CompetenciaInvalida(ErroRH):
    """O mês pedido para a folha não existe ou ainda não pode ser usado."""


class BeneficioInvalido(ErroRH):
    """O benefício não vale para esse funcionário ou tem valores errados."""


class ReajusteInvalido(ErroRH):
    """O pedido de reajuste não pode ser feito ou aplicado."""


class PeriodoInvalido(ErroRH):
    """O período pedido para um relatório termina antes de começar."""


class AvaliacaoInvalida(ErroRH):
    """A avaliação não segue as regras (nota, comentário, prazo)."""


class MetaInvalida(ErroRH):
    """A meta não tem descrição ou o prazo não faz sentido."""


class TreinamentoInvalido(ErroRH):
    """O treinamento tem nome, carga horária ou data errados."""


class VagaNaoEncontrada(ErroRH):
    """Não há vaga com esse código."""


class VagaFechada(ErroRH):
    """A vaga não está aberta para receber candidaturas."""


class CandidaturaDuplicada(ErroRH):
    """A pessoa já se candidatou a essa vaga."""


class CandidaturaInvalida(ErroRH):
    """A candidatura ou o candidato não seguem as regras da vaga."""


class CandidatoNaoAprovado(ErroRH):
    """Só quem foi aprovado no processo seletivo pode ser contratado."""


class RescisaoInvalida(ErroRH):
    """A rescisão não pode ser feita nessa data ou desse jeito."""
