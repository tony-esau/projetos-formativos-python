import pytest

from interface import menu_relatorios, menu_rh
from interface.exemplo import empresa_de_exemplo
from rh.relatorios.relatorio import Coluna, Relatorio


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


def test_larguras_seguem_o_maior_texto():
    rel = Relatorio("x", (Coluna("Nome"), Coluna("Obs")),
                    [("Ana Souza", "a" * 40)])
    # "Ana Souza" tem 9 letras; a observação passa do limite.
    assert menu_relatorios.larguras(rel) == [
        ("Nome", 9), ("Obs", menu_relatorios.LARGURA_MAXIMA)]


def test_mostrar_relatorio(capsys):
    rel = Relatorio("Teste", (Coluna("Nome"),), [("Ana",)], "Uma nota.")
    menu_relatorios.mostrar_relatorio(rel)
    saida = capsys.readouterr().out
    assert "TESTE ──" in saida and "Ana" in saida
    assert "Uma nota." in saida


def test_quadro_exportado(digitar, empresa, tmp_path, capsys):
    digitar("1", "2", "n", "", "0")   # quadro, CSV, sem abrir a pasta
    menu_relatorios.menu_relatorios(empresa, tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.name.startswith("quadro-de-pessoal-")
    assert "Total;7;6;0;1" in arquivo.read_text(encoding="utf-8-sig")
    assert "Arquivo salvo" in capsys.readouterr().out


def test_sem_exportar(digitar, empresa, tmp_path):
    digitar("2", "0", "", "0")      # 0: não exporta
    menu_relatorios.menu_relatorios(empresa, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_rotatividade_pede_o_periodo(digitar, empresa, tmp_path, capsys):
    digitar("3", "01/01/2026", "", "0", "", "0")
    menu_relatorios.menu_relatorios(empresa, tmp_path)
    assert "ROTATIVIDADE DE 01/01/2026" in capsys.readouterr().out


def test_folha_por_setor(digitar, empresa, tmp_path, capsys):
    digitar("6", "1", "0", "", "0")   # a única folha do exemplo
    menu_relatorios.menu_relatorios(empresa, tmp_path)
    saida = capsys.readouterr().out
    assert "POR SETOR (PAGA)" in saida and "100,0%" in saida


def test_periodo_invertido_vira_mensagem(digitar, empresa, tmp_path,
                                         capsys):
    digitar("4", "10/12/2026", "01/12/2026", "", "0")
    menu_relatorios.menu_relatorios(empresa, tmp_path)
    assert "O fim do período" in capsys.readouterr().out


def test_relatorio_vazio_nao_oferece_csv(digitar, tmp_path, capsys):
    from rh.organizacao.empresa import Empresa
    digitar("7", "", "0")           # evolução, sem folha nenhuma
    menu_relatorios.menu_relatorios(Empresa("Vazia"), tmp_path)
    assert "(nada para mostrar)" in capsys.readouterr().out


def test_menu_do_rh_tem_os_submenus_novos(digitar, empresa, capsys):
    digitar("0")
    menu_rh.menu_rh(empresa, empresa.buscar_por_matricula(2), lambda: None)
    saida = capsys.readouterr().out
    for texto in ("Ponto e afastamentos", "Salários e benefícios",
                  "Relatórios"):
        assert texto in saida
    assert "Gerência" not in saida


def test_desempenho_por_setor_pede_o_ano(digitar, empresa, tmp_path,
                                         capsys):
    digitar("9", "20", "2025", "0", "", "0")   # "20" é recusado
    menu_relatorios.menu_relatorios(empresa, tmp_path)
    saida = capsys.readouterr().out
    assert "4 algarismos" in saida
    assert "DESEMPENHO DE 2025 POR SETOR" in saida


def test_funil_de_recrutamento(digitar, empresa, tmp_path, capsys):
    digitar("11", "0", "", "0")
    menu_relatorios.menu_relatorios(empresa, tmp_path)
    assert "1. Desenvolvedor" in capsys.readouterr().out
