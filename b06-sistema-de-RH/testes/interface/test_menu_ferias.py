from datetime import date, timedelta

from rh.solicitacao import StatusSolicitacao

from interface import menu_ferias
from interface.exemplo import empresa_de_exemplo


def segunda_daqui_a(dias: int) -> date:
    """Uma segunda-feira a pelo menos tantos dias de hoje."""

    dia = date.today() + timedelta(days=dias)
    return dia + timedelta(days=(7 - dia.weekday()) % 7)


def test_pedir_ferias(digitar, capsys):
    helena = empresa_de_exemplo(completa=False).buscar_por_matricula(8)
    inicio = segunda_daqui_a(40)
    digitar(inicio.strftime("%d/%m/%Y"), "15")
    menu_ferias.pedir_ferias(helena)
    # As férias antigas do exemplo (se houver) vêm antes: o pedido novo
    # é o último.
    pedido = helena.solicitacoes_ferias()[-1]
    assert pedido.inicio == inicio and pedido.dias == 15
    assert "Pedido feito" in capsys.readouterr().out


def test_gestora_aprova_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    ana, elias = (empresa.buscar_por_matricula(m) for m in (4, 5))
    digitar("1", "s")            # o único pedido, e aprovar
    menu_ferias.decidir_ferias(ana)
    # O pedido novo é o último: os anteriores são férias já tiradas.
    pedido = elias.solicitacoes_ferias()[-1]
    assert pedido.status is StatusSolicitacao.APROVADA


def test_gerente_recusa_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    carla, bruno = (empresa.buscar_por_matricula(m) for m in (1, 3))
    digitar("1", "n", "Auditoria em fevereiro")
    menu_ferias.decidir_ferias(carla)
    pedido = bruno.solicitacoes_ferias()[-1]
    assert pedido.motivo_recusa == "Auditoria em fevereiro"


def test_nada_para_decidir(digitar, capsys):
    ana = empresa_de_exemplo(completa=False).buscar_por_matricula(4)
    digitar("1", "s")
    menu_ferias.decidir_ferias(ana)
    digitar()                    # agora não pode perguntar nada
    menu_ferias.decidir_ferias(ana)
    assert "Não há nada para escolher" in capsys.readouterr().out


def test_cancelar_pela_tela(digitar):
    fernanda = empresa_de_exemplo(completa=False).buscar_por_matricula(6)
    digitar("1", "s")
    menu_ferias.cancelar_ferias(fernanda)
    # Só o pedido futuro aparece na lista: as férias passadas não.
    pedido = fernanda.solicitacoes_ferias()[-1]
    assert pedido.status is StatusSolicitacao.CANCELADA


def test_mostrar_ferias(capsys):
    fernanda = empresa_de_exemplo(completa=False).buscar_por_matricula(6)
    menu_ferias.mostrar_ferias(fernanda)
    saida = capsys.readouterr().out
    assert "Saldo: " in saida
    assert "aprovada" in saida
    assert "tirar até" in saida


def test_resumo_na_ficha():
    fernanda = empresa_de_exemplo(completa=False).buscar_por_matricula(6)
    assert "próximas:" in menu_ferias.resumo_ferias(fernanda)
