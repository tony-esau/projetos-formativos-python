from datetime import timedelta

from interface import menu_ponto
from interface.exemplo import empresa_de_exemplo


def test_bater_ponto_pela_tela(capsys):
    # A Carla (1) já bateu as 4 batidas de ontem; hoje começa do zero.
    carla = empresa_de_exemplo(completa=False).buscar_por_matricula(1)
    menu_ponto.bater_ponto(carla)
    assert "Entrada" in capsys.readouterr().out


def test_mostrar_ponto(capsys):
    helena = empresa_de_exemplo(completa=False).buscar_por_matricula(8)
    menu_ponto.mostrar_ponto(helena)
    saida = capsys.readouterr().out
    assert "08:00 12:00 13:00" in saida
    assert "banco de horas +" in saida


def test_tabela_mostra_falta_e_fim_de_semana():
    empresa = empresa_de_exemplo(completa=False)
    helena = empresa.buscar_por_matricula(8)
    # Apaga as batidas do primeiro dia simulado: vira falta.
    primeiro = helena.registros_ponto()[0].quando.date()
    restantes = [r for r in helena.registros_ponto()
                 if r.quando.date() != primeiro]
    helena._ponto._restaurar(primeiro, restantes, {})
    linhas = menu_ponto.linhas_do_ponto(helena, primeiro + timedelta(6))
    situacoes = [linha[2] for linha in linhas]
    assert "FALTA" in situacoes
    assert "fim de semana" in situacoes


def test_gestora_justifica_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    ana, helena = (empresa.buscar_por_matricula(m) for m in (4, 8))
    primeiro = helena.registros_ponto()[0].quando.date()
    restantes = [r for r in helena.registros_ponto()
                 if r.quando.date() != primeiro]
    helena._ponto._restaurar(primeiro, restantes, {})
    equipe = [f.nome for f in ana.consultar_equipe()]
    # A falta mais antiga é a que acabamos de criar: é a opção 1.
    digitar(str(equipe.index("Helena Rocha") + 1), "1", "Atestado")
    menu_ponto.justificar_falta(ana)
    assert primeiro not in helena.faltas()
