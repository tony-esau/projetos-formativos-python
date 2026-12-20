from pathlib import Path

import pytest

from interface import importacao
from interface.exemplo import empresa_de_exemplo

CABECALHO = "Nome;CPF;Cargo;Setor;Salário;Admissão"


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


@pytest.mark.parametrize("texto, esperado", [
    ("  '/tmp/a b.csv' ", "/tmp/a b.csv"),
    ('"/tmp/x.xlsx"', "/tmp/x.xlsx"),
    ("file:///tmp/a%20b.csv", "/tmp/a b.csv"),
])
def test_caminho_colado_ou_arrastado(texto, esperado):
    assert importacao.caminho_digitado(texto) == Path(esperado)


def test_caminho_com_til():
    assert importacao.caminho_digitado("~/x.csv") == Path.home() / "x.csv"


def test_importar_pela_tela(digitar, empresa, tmp_path, capsys):
    caminho = tmp_path / "p.csv"
    caminho.write_text(f"{CABECALHO}\n"
                       "Maria;246.813.579-28;Desenvolvedor;TI;5000;"
                       "02/01/2026\n"
                       "João;111.111.111-11;Desenvolvedor;TI;5000;"
                       "02/01/2026\n", encoding="utf-8")
    digitar(f"'{caminho}'", "s")
    importacao.importar_planilha(empresa, empresa.buscar_por_matricula(2))
    saida = capsys.readouterr().out
    assert "PRONTAS PARA ENTRAR (1)" in saida
    assert "COM PROBLEMA (1)" in saida and "CPF inválido" in saida
    assert "1 pessoa(s) admitida(s), matrículas 9 a 9" in saida
    assert empresa.buscar_por_matricula(9).nome == "Maria"


def test_nada_para_importar(digitar, empresa, tmp_path, capsys):
    caminho = tmp_path / "p.csv"
    caminho.write_text(f"{CABECALHO}\nJoão;111.111.111-11;X;Y;1;"
                       "02/01/2026\n", encoding="utf-8")
    digitar(str(caminho))
    importacao.importar_planilha(empresa, empresa.buscar_por_matricula(2))
    assert "Nenhuma linha pode entrar" in capsys.readouterr().out
    assert len(empresa.funcionarios()) == 8


def test_desistir_e_cancelar(digitar, empresa, tmp_path):
    caminho = tmp_path / "p.csv"
    caminho.write_text(f"{CABECALHO}\nMaria;246.813.579-28;Desenvolvedor;"
                       "TI;5000;02/01/2026\n", encoding="utf-8")
    digitar(str(caminho), "n")
    importacao.importar_planilha(empresa, empresa.buscar_por_matricula(2))
    digitar("")                  # Enter cancela
    importacao.importar_planilha(empresa, empresa.buscar_por_matricula(2))
    assert len(empresa.funcionarios()) == 8


def test_baixar_modelo(digitar, empresa, tmp_path):
    digitar("n")                 # não abre a pasta
    importacao.baixar_modelo(empresa, tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.stem == "modelo-de-importacao"
