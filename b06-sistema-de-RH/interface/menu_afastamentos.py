"""As telas de atestados e afastamentos."""

from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.ponto.afastamento import TipoAfastamento
from rh.solicitacao import StatusSolicitacao

from interface import entrada, tela


def enviar_atestado(funcionario: Funcionario):
    """Pergunta as datas e o nome do arquivo e envia o atestado."""

    tela.texto("Informe só as datas e o arquivo. O diagnóstico não é pedido:")
    tela.texto("é um dado de saúde, e o RH não precisa dele.\n")
    inicio = entrada.ler_data("Primeiro dia do atestado")
    dias = entrada.ler_inteiro("Quantos dias", 1, 365)
    arquivo = entrada.ler_texto("Nome do arquivo (ex.: atestado.pdf)")
    atestado = funcionario.enviar_atestado(inicio, dias, arquivo)
    tela.sucesso(f"Atestado enviado: {atestado}. O RH vai validar.")


def mostrar_afastamentos(funcionario: Funcionario):
    """Lista os atestados e os afastamentos da pessoa."""

    tela.secao("Atestados")
    for atestado in funcionario.atestados():
        motivo = (f", motivo: {atestado.motivo_recusa}"
                  if atestado.motivo_recusa else "")
        tela.texto(f"  {atestado}, arquivo {atestado.arquivo}{motivo}")
    if not funcionario.atestados():
        tela.texto("  (nenhum)")
    tela.secao("Afastamentos")
    for afastamento in funcionario.afastamentos():
        origem = ", com atestado" if afastamento.atestado else ""
        tela.texto(f"  {afastamento}{origem}")
    if not funcionario.afastamentos():
        tela.texto("  (nenhum)")


def resumo_afastamentos(funcionario: Funcionario) -> str:
    """Uma linha para a ficha: afastado hoje? quantos pendentes?"""

    pendentes = sum(1 for a in funcionario.atestados()
                    if a.status is StatusSolicitacao.PENDENTE)
    situacao = ("afastado(a) hoje" if funcionario.afastado_em(entrada.hoje())
                else "trabalhando")
    return (f"Afastamentos: {situacao}, {len(funcionario.afastamentos())} "
            f"registrado(s), {pendentes} atestado(s) pendente(s)")


def escolher_tipo() -> TipoAfastamento | None:
    """Mostra os tipos de afastamento e devolve o escolhido."""

    # list(TipoAfastamento) percorre os valores do Enum, na ordem.
    return entrada.escolher_item("Tipo de afastamento",
                                 list(TipoAfastamento),
                                 lambda tipo: tipo.value)


def validar_atestados(analista: AnalistaRH):
    """Mostra os atestados pendentes e valida ou recusa um deles."""

    escolha = entrada.escolher_item(
        "Atestados esperando validação", analista.atestados_pendentes(),
        lambda par: f"{par[0].nome}: {par[1]}, arquivo {par[1].arquivo}")
    if escolha is None:
        return
    funcionario, atestado = escolha
    if entrada.confirmar("Validar este atestado?"):
        tipo = escolher_tipo()
        if tipo is None:
            return
        afastamento = analista.validar_atestado(funcionario, atestado, tipo)
        tela.sucesso(f"Validado. Afastamento registrado: {afastamento}.")
    else:
        motivo = entrada.ler_texto("Motivo da recusa")
        analista.recusar_atestado(funcionario, atestado, motivo)
        tela.sucesso("Atestado recusado.")
