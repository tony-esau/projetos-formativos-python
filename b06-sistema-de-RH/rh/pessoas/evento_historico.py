"""O histórico do funcionário: cada mudança vira um evento registrado."""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum


class TipoEvento(Enum):
    """Os tipos de mudança que ficam no histórico de um funcionário."""

    ADMISSAO = "Admissão"
    REAJUSTE = "Reajuste"
    MUDANCA_DE_CARGO = "Mudança de cargo"
    TRANSFERENCIA = "Transferência"
    PROMOCAO = "Promoção"
    DESLIGAMENTO = "Desligamento"
    CONTATO = "Contato"
    SENHA = "Senha"
    FERIAS = "Férias"
    PONTO = "Ponto"
    ATESTADO = "Atestado"
    AFASTAMENTO = "Afastamento"
    VINCULO = "Vínculo"
    DEPENDENTES = "Dependentes"
    BENEFICIO = "Benefício"
    AVALIACAO = "Avaliação"
    META = "Meta"
    TREINAMENTO = "Treinamento"
    CANDIDATURA = "Candidatura"
    # Para o registro da empresa:
    FOLHA = "Folha de pagamento"
    REAJUSTE_SOLICITADO = "Pedido de reajuste"
    REAJUSTE_COLETIVO = "Reajuste coletivo"
    # Os tipos abaixo vão para o registro da empresa, e não para o
    # histórico de uma pessoa.
    CADASTRO_DE_SETOR = "Cadastro de setor"
    CADASTRO_DE_CARGO = "Cadastro de cargo"
    FAIXA_SALARIAL = "Faixa salarial"
    GESTAO_DE_SETOR = "Gestão de setor"
    VAGA = "Vaga"
    CONTRATACAO = "Contratação"


def agora() -> datetime:
    """Data e hora atuais, com o fuso do computador e sem microssegundos.

    O fuso (por exemplo, -03:00) entra para o horário não ficar ambíguo
    se o arquivo for aberto num computador com outro fuso.
    """

    return datetime.now().astimezone().replace(microsecond=0)


@dataclass(frozen=True)
class EventoHistorico:
    """Um registro do histórico. Depois de criado, não pode ser alterado.

    O @dataclass cria sozinho o __init__, o __repr__ e o __eq__ a partir
    dos atributos abaixo. O frozen=True deixa o objeto imutável: um
    histórico que pudesse ser editado não serviria de registro.

    São duas datas diferentes:
    - data: quando o fato vale (uma admissão pode ser lançada com a
      data de ontem);
    - registrado_em: o momento exato em que o sistema gravou o evento.
      Fica None só em eventos de arquivos antigos, de antes desse campo.

    registrado_por é a matrícula de quem fez a mudança, ou None quando
    não houve uma pessoa (dados de exemplo ou arquivos antigos).
    """

    data: date
    tipo: TipoEvento
    descricao: str
    # default_factory chama agora() a cada evento novo. Um default comum
    # (= agora()) seria calculado uma única vez, ao carregar a classe.
    registrado_em: datetime | None = field(default_factory=agora)
    registrado_por: int | None = None

    def __str__(self) -> str:
        """'05/11/2026 · Admissão · Admitida no setor Financeiro'."""

        return (f"{self.data.strftime('%d/%m/%Y')} · {self.tipo.value} · "
                f"{self.descricao}")

    def momento_do_registro(self) -> str:
        """'16/12/2026 15:51:07', ou 'horário desconhecido'."""

        if self.registrado_em is None:
            return "horário desconhecido"
        return self.registrado_em.strftime("%d/%m/%Y %H:%M:%S")
