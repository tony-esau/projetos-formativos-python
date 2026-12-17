from datetime import date, timedelta

from rh.rotinas.alerta import Alerta, TipoAlerta

from interface import menu_avisos, menu_rh
from interface.exemplo import empresa_de_exemplo


def test_avisos_agrupados_por_tipo(capsys):
    alertas = [Alerta(TipoAlerta.PONTO_ABERTO, 3, "Bruno: entrada"),
               Alerta(TipoAlerta.FALTAS, 3, "Bruno: 1 falta"),
               Alerta(TipoAlerta.FALTAS, 8, "Helena: 2 faltas")]
    menu_avisos.mostrar_avisos(alertas)
    saida = capsys.readouterr().out
    assert saida.count("--- Faltas sem justificativa ---") == 1
    assert saida.index("Ponto em aberto") < saida.index("Faltas")


def test_sem_avisos(capsys):
    menu_avisos.mostrar_avisos([])
    assert "Está tudo em dia" in capsys.readouterr().out


def test_texto_da_opcao():
    assert menu_avisos.texto_da_opcao([]) == "Avisos (nenhum)"
    alerta = Alerta(TipoAlerta.FALTAS, 1, "x")
    assert menu_avisos.texto_da_opcao([alerta, alerta]) == "Avisos (2)"


def test_lancar_batida_pela_tela(digitar):
    empresa = empresa_de_exemplo()
    davi, helena = (empresa.buscar_por_matricula(m) for m in (2, 8))
    # Apaga a saída do último dia trabalhado da Helena e o RH lança.
    *anteriores, ultima = helena.registros_ponto()
    helena._ponto._restaurar(helena._ponto.inicio, anteriores, {})
    dia = ultima.quando.date()
    digitar("8", dia.strftime("%d/%m/%Y"), "17:30")
    menu_rh.lancar_batida(empresa, davi)
    assert helena.registros_ponto()[-1].quando.strftime("%H:%M") == "17:30"
