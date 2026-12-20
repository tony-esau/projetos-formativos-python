from datetime import date, timedelta

from rh.ponto.afastamento import TipoAfastamento
from rh.solicitacao import StatusSolicitacao

from interface import menu_afastamentos, menu_rh
from interface.exemplo import empresa_de_exemplo


def test_enviar_atestado_pela_tela(digitar, capsys):
    bruno = empresa_de_exemplo(completa=False).buscar_por_matricula(3)
    ontem = date.today() - timedelta(days=1)
    digitar(ontem.strftime("%d/%m/%Y"), "1", "atestado_bruno.pdf")
    menu_afastamentos.enviar_atestado(bruno)
    [atestado] = bruno.atestados()
    assert atestado.inicio == ontem
    assert "O RH vai validar" in capsys.readouterr().out


def test_validar_pela_tela_com_tipo(digitar):
    empresa = empresa_de_exemplo(completa=False)
    davi, helena = (empresa.buscar_por_matricula(m) for m in (2, 8))
    tipos = list(TipoAfastamento)
    escolha = tipos.index(TipoAfastamento.ACIDENTE_DE_TRABALHO) + 1
    digitar("1", "s", str(escolha))
    menu_afastamentos.validar_atestados(davi)
    [afastamento] = helena.afastamentos()
    assert afastamento.tipo is TipoAfastamento.ACIDENTE_DE_TRABALHO
    assert helena.faltas() == []


def test_recusar_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    davi, helena = (empresa.buscar_por_matricula(m) for m in (2, 8))
    digitar("1", "n", "Sem assinatura do médico")
    menu_afastamentos.validar_atestados(davi)
    [atestado] = helena.atestados()
    assert atestado.status is StatusSolicitacao.RECUSADA


def test_registrar_afastamento_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    davi, fernanda = (empresa.buscar_por_matricula(m) for m in (2, 6))
    tipo = list(TipoAfastamento).index(TipoAfastamento.OUTRO) + 1
    digitar("6", str(tipo), "01/03/2027", "05/03/2027")
    menu_rh.registrar_afastamento(empresa, davi)
    [afastamento] = fernanda.afastamentos()
    assert afastamento.dias() == 5


def test_mostrar_e_resumo(capsys):
    helena = empresa_de_exemplo(completa=False).buscar_por_matricula(8)
    menu_afastamentos.mostrar_afastamentos(helena)
    saida = capsys.readouterr().out
    assert "atestado_helena.pdf" in saida
    assert "1 atestado(s) pendente(s)" in \
        menu_afastamentos.resumo_afastamentos(helena)
