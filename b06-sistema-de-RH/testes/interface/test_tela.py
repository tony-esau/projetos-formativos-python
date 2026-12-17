from interface import tela


def test_tabela_alinha_e_corta(capsys):
    tela.tabela([("Nome", 6), ("Setor", 5)],
                [["Ana", "TI"], ["Fernanda", "Vendas"]])
    linhas = capsys.readouterr().out.splitlines()
    assert linhas[0] == "Nome    Setor"
    assert linhas[1] == "------  -----"
    assert linhas[2] == "Ana     TI   "
    assert linhas[3] == "Ferna…  Vend…"


def test_tabela_vazia(capsys):
    tela.tabela([("Nome", 6)], [])
    assert "(nada para mostrar)" in capsys.readouterr().out
