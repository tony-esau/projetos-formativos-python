from decimal import Decimal

from interface import menu_rh
from interface.exemplo import empresa_de_exemplo


def test_admitir_pela_interface(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    davi = empresa.buscar_por_matricula(2)
    digitar("João Pedro", "111.444.777-35",
            "4",                 # cargo: Desenvolvedor
            "3",                 # setor: TI
            "9500", "6000",      # o primeiro está fora da faixa
            "1",                 # vínculo: CLT
            "",                  # data: hoje
            "email-ruim", "joao@x.com",
            "")                  # sem telefone
    menu_rh.admitir(empresa, davi)
    joao = empresa.buscar_por_matricula(9)
    assert joao.nome == "João Pedro"
    assert joao.setor.nome == "TI"
    assert joao.salario == Decimal("6000")
    assert "matrícula 9" in capsys.readouterr().out


def test_admitir_cancelado_no_cargo(digitar):
    empresa = empresa_de_exemplo(completa=False)
    digitar("João Pedro", "111.444.777-35", "0")
    menu_rh.admitir(empresa, empresa.buscar_por_matricula(2))
    assert len(empresa.funcionarios()) == 8


def test_nao_desliga_a_si_mesmo(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    davi = empresa.buscar_por_matricula(2)
    digitar("2")
    menu_rh.desligar(empresa, davi)
    assert davi.ativo
    assert "a si mesmo" in capsys.readouterr().out


def test_ficha_mostra_quem_fez(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    digitar("5")                 # Elias, admitido pelo Davi
    menu_rh.ver_ficha(empresa)
    saida = capsys.readouterr().out
    assert "por Davi Melo (matr. 2)" in saida


def test_registro_da_empresa_na_tela(capsys):
    empresa = empresa_de_exemplo(completa=False)
    menu_rh.ver_registro_da_empresa(empresa)
    saida = capsys.readouterr().out
    assert "Cargo Desenvolvedor cadastrado" in saida
    assert "por Carla Lima (matr. 1)" in saida


def test_promover_pela_interface(digitar):
    empresa = empresa_de_exemplo(completa=False)
    carla = empresa.buscar_por_matricula(1)
    digitar("3", "1")            # Bruno, setor Financeiro
    menu_rh.promover(empresa, carla)
    assert empresa.buscar_setor("Financeiro").gestor.nome == "Bruno Reis"
