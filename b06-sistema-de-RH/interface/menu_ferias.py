"""As telas de férias: ver, pedir, cancelar e decidir."""

from rh.pessoas.funcionario import Funcionario
from rh.solicitacao import StatusSolicitacao

from interface import entrada, tela


def mostrar_ferias(funcionario: Funcionario):
    """Mostra o saldo, os períodos e os pedidos de férias."""

    tela.texto(f"Saldo: {funcionario.saldo_ferias()} dia(s)")
    tela.secao("Períodos aquisitivos")
    periodos = funcionario.periodos_aquisitivos()
    for periodo in periodos:
        prazo = f"tirar até {periodo.limite_para_gozo():%d/%m/%Y}"
        if periodo.vencido(entrada.hoje()):
            prazo = "VENCIDO: as férias serão pagas em dobro"
        tela.texto(f"  {periodo}: {prazo}")
    if not periodos:
        tela.texto("  (o primeiro período se completa 12 meses depois da "
                   "admissão)")
    tela.secao("Pedidos")
    for pedido in funcionario.solicitacoes_ferias():
        motivo = (f", motivo: {pedido.motivo_recusa}"
                  if pedido.motivo_recusa else "")
        tela.texto(f"  {pedido}{motivo}")
    if not funcionario.solicitacoes_ferias():
        tela.texto("  (nenhum pedido)")


def pedir_ferias(funcionario: Funcionario):
    """Pergunta o início e a quantidade de dias e faz o pedido."""

    tela.texto(f"Saldo: {funcionario.saldo_ferias()} dia(s). Até 3 partes: "
               f"uma com pelo menos 14 dias, as outras com pelo menos 5.\n")
    inicio = entrada.ler_data("Primeiro dia de férias")
    dias = entrada.ler_inteiro("Quantos dias", 1, 30)
    pedido = funcionario.solicitar_ferias(inicio, dias)
    tela.sucesso(f"Pedido feito: {pedido}. Agora é esperar a decisão.")


def cancelar_ferias(funcionario: Funcionario):
    """Escolhe um pedido que ainda não começou e o cancela."""

    ativos = [s for s in funcionario.solicitacoes_ferias()
              if s.ativa and s.inicio > entrada.hoje()]
    pedido = entrada.escolher_item("Pedidos que ainda podem ser "
                                   "cancelados", ativos)
    if pedido is not None and entrada.confirmar("Cancelar este pedido?"):
        funcionario.cancelar_ferias(pedido)
        tela.sucesso("Pedido cancelado.")


def decidir_ferias(decisor):
    """Mostra os pedidos pendentes e aprova ou recusa um deles.

    Serve para o Gestor e para o GerenteRH: os dois têm os métodos
    ferias_pendentes, aprovar_ferias e recusar_ferias. A função não
    pergunta a classe, só usa os métodos (duck typing).
    """

    pendentes = decisor.ferias_pendentes()
    escolha = entrada.escolher_item(
        "Pedidos esperando decisão", pendentes,
        lambda par: f"{par[0].nome}: {par[1]}")
    if escolha is None:
        return
    # Desempacotar a tupla: cada par vira duas variáveis.
    funcionario, pedido = escolha
    tela.texto(f"\nSaldo de {funcionario.nome}: "
               f"{funcionario.saldo_ferias()} dia(s), já contando este "
               f"pedido.")
    if entrada.confirmar("Aprovar?"):
        decisor.aprovar_ferias(funcionario, pedido)
        tela.sucesso("Férias aprovadas.")
    else:
        motivo = entrada.ler_texto("Motivo da recusa")
        decisor.recusar_ferias(funcionario, pedido, motivo)
        tela.sucesso("Férias recusadas.")


def resumo_ferias(funcionario: Funcionario) -> str:
    """Uma linha com o saldo e o próximo período de férias aprovado."""

    aprovadas = [s for s in funcionario.solicitacoes_ferias()
                 if s.status is StatusSolicitacao.APROVADA
                 and s.fim() >= entrada.hoje()]
    proximas = (f"; próximas: {aprovadas[0]}" if aprovadas else "")
    return f"Férias: saldo de {funcionario.saldo_ferias()} dia(s){proximas}"
