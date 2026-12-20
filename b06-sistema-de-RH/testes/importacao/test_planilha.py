from datetime import date, datetime
from decimal import Decimal

import pytest

from interface.exemplo import empresa_de_exemplo
from rh.excecoes import ArquivoInvalido
from rh.importacao import planilha

HOJE = date(2026, 12, 17)
CABECALHO = ("Nome;CPF;Cargo;Setor;Salário;Admissão;Vínculo;E-mail;"
             "Telefone;Dependentes")


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


def escrever(tmp_path, *linhas, nome="pessoas.csv"):
    caminho = tmp_path / nome
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8-sig")
    return caminho


def test_ler_csv_com_ponto_e_virgula(tmp_path):
    caminho = escrever(tmp_path, CABECALHO,
                       "Maria;529.982.247-25;Desenvolvedor;TI;5000;"
                       "02/01/2026;;;;", ";;;;;;;;;")
    [(numero, valores)] = planilha.ler(caminho)
    assert numero == 2
    assert valores["nome"] == "Maria" and valores["salario"] == "5000"


def test_ler_csv_com_virgula_e_titulos_parecidos(tmp_path):
    caminho = escrever(tmp_path,
                       "nome,cpf,cargo,setor,salario,data de admissao",
                       "Maria,529.982.247-25,Desenvolvedor,TI,5000,"
                       "02/01/2026")
    [(_, valores)] = planilha.ler(caminho)
    assert valores["admissao"] == "02/01/2026"


def test_cabecalho_pode_vir_depois_de_um_titulo(tmp_path):
    caminho = escrever(tmp_path, "Admissões de janeiro", "", CABECALHO,
                       "Maria;529.982.247-25;Desenvolvedor;TI;5000;"
                       "02/01/2026;;;;")
    [(numero, _)] = planilha.ler(caminho)
    assert numero == 4


@pytest.mark.parametrize("conteudo, mensagem", [
    ("Pessoa;CPF", "falta a coluna Nome"),
    ("Nome;CPF;Cargo", "Faltam as colunas: Setor, Salário, Admissão"),
])
def test_cabecalho_incompleto(tmp_path, conteudo, mensagem):
    with pytest.raises(ArquivoInvalido, match=mensagem):
        planilha.ler(escrever(tmp_path, conteudo))


def test_arquivo_que_nao_existe_ou_de_outro_tipo(tmp_path):
    with pytest.raises(ArquivoInvalido, match="não encontrado"):
        planilha.ler(tmp_path / "nada.csv")
    with pytest.raises(ArquivoInvalido, match=".xlsx ou um arquivo .csv"):
        planilha.ler(escrever(tmp_path, "x", nome="pessoas.txt"))


def test_conferir_separa_boas_e_ruins(tmp_path, empresa):
    caminho = escrever(
        tmp_path, CABECALHO,
        "Maria da Silva;246.813.579-28;Desenvolvedor;TI;5.000,00;"
        "02/01/2026;Estágio;maria@x.com;(88) 99999-1234;1",
        "João;111.111.111-11;Astronauta;Lua;abc;31/02/2026;Freela;"
        "nao;123;x",
        "Repetida;246.813.579-28;Vendedor;Vendas;2000;02/01/2026;;;;",
        "Cara;418.273.650-80;Vendedor;Vendas;99000;02/01/2026;;;;",
        "Futura;305.918.264-70;Vendedor;Vendas;2000;02/01/2027;;;;",
        "Já existe;996.030.824-30;Vendedor;Vendas;2000;02/01/2026;;;;",
        "Sem CPF;;Vendedor;Vendas;2000;02/01/2026;;;;")
    validas, erros = planilha.conferir(planilha.ler(caminho), empresa,
                                       HOJE)
    [maria] = validas
    assert (maria.numero, maria.salario, maria.vinculo.tipo(),
            maria.dependentes) == (2, Decimal("5000.00"), "Estágio", 1)
    textos = {e.numero: str(e) for e in erros}
    assert textos[3].count(";") == 8      # os 9 campos errados juntos
    assert "o cargo Astronauta não existe" in textos[3]
    assert "CPF repetido (já está na linha 2)" in textos[4]
    assert "fora da faixa do cargo Vendedor" in textos[5]
    assert "depois de hoje" in textos[6]
    assert "já existe um funcionário ativo" in textos[7]
    assert textos[8] == "Linha 8 (Sem CPF): falta cpf"


def test_importar_admite_e_define_dependentes(tmp_path, empresa):
    caminho = escrever(tmp_path, CABECALHO,
                       "Maria;246.813.579-28;Desenvolvedor;TI;5000;"
                       "02/01/2026;;;;2")
    validas, _ = planilha.conferir(planilha.ler(caminho), empresa, HOJE)
    davi = empresa.buscar_por_matricula(2)
    [maria], falhas = planilha.importar(davi, validas)
    assert falhas == []
    assert maria.matricula == 9 and maria.dependentes_ir == 2
    assert maria.data_admissao == date(2026, 1, 2)


def test_modelo_em_csv_volta_pela_importacao(tmp_path, empresa):
    caminho = planilha.salvar_modelo_csv(empresa, tmp_path / "m.csv")
    validas, erros = planilha.conferir(planilha.ler(caminho), empresa,
                                       HOJE)
    assert len(validas) == 1 and erros == []


def test_modelo_no_excel_volta_pela_importacao(tmp_path, empresa):
    openpyxl = pytest.importorskip("openpyxl")
    caminho = planilha.salvar_modelo_xlsx(empresa, tmp_path / "m.xlsx")
    assert openpyxl.load_workbook(caminho).sheetnames == [
        "Funcionários", "Instruções"]
    validas, erros = planilha.conferir(planilha.ler(caminho), empresa,
                                       HOJE)
    assert len(validas) == 1 and erros == []


def test_xlsx_com_numeros_e_datas_de_verdade(tmp_path, empresa):
    openpyxl = pytest.importorskip("openpyxl")
    livro = openpyxl.Workbook()
    aba = livro.active
    aba.append(["Nome", "CPF", "Cargo", "Setor", "Salário", "Admissão",
                "Dependentes"])
    aba.append(["Maria", "246.813.579-28", "Desenvolvedor", "TI", 5000.0,
                datetime(2026, 1, 2), 1.0])
    livro.save(tmp_path / "p.xlsx")
    [linha], erros = planilha.conferir(planilha.ler(tmp_path / "p.xlsx"),
                                       empresa, HOJE)
    assert erros == []
    assert linha.admissao == date(2026, 1, 2) and linha.dependentes == 1
