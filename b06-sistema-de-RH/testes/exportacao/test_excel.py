from datetime import date, datetime
from decimal import Decimal

import pytest

openpyxl = pytest.importorskip("openpyxl")

from interface.exemplo import empresa_de_exemplo  # noqa: E402
from rh.exportacao.excel import (e_total, grafico_do_relatorio,  # noqa: E402
                                 nome_da_aba, salvar_xlsx,
                                 valor_para_excel)
from rh.exportacao.painel_excel import (cadastro, gerar_painel,  # noqa: E402
                                        holerites)
from rh.relatorios.relatorio import (Coluna, Relatorio,  # noqa: E402
                                     TipoColuna as T)

HOJE = date(2026, 12, 17)


@pytest.fixture
def relatorio():
    return Relatorio("Quadro de pessoal",
                     (Coluna("Setor"), Coluna("CLT", T.INTEIRO),
                      Coluna("Estágio", T.INTEIRO), Coluna("PJ", T.INTEIRO),
                      Coluna("Custo", T.DINHEIRO),
                      Coluna("Parte", T.PERCENTUAL),
                      Coluna("Desde", T.DATA)),
                     [("RH", 2, 0, 0, Decimal("1234.5"), Decimal("40"),
                       date(2020, 1, 2)),
                      ("TI", 3, 1, 1, Decimal("10"), None, None),
                      ("Total", 5, 1, 1, Decimal("1244.5"), Decimal("100"),
                       None)], "Uma observação.")


def test_valores_viram_tipos_da_planilha():
    assert valor_para_excel(Decimal("1234.5"), T.DINHEIRO) == 1234.5
    assert valor_para_excel(Decimal("15.4"), T.PERCENTUAL) == \
        pytest.approx(0.154)
    assert valor_para_excel(None, T.PERCENTUAL) is None


def test_nome_da_aba_que_o_excel_aceita():
    assert nome_da_aba("Faltas de 01/11/2026 a 17/12/2026") == \
        "Faltas de 01-11-2026 a 17-12-20"


def test_linha_de_total():
    assert e_total(("Total", 1)) and e_total(("Totais",))
    assert not e_total(("TI", 1)) and not e_total(())


def test_grafico_escolhido_pelo_titulo(relatorio):
    assert grafico_do_relatorio(relatorio)[0] == "barra"
    assert grafico_do_relatorio(Relatorio("Outro", ())) is None


def test_salvar_xlsx(relatorio, tmp_path):
    caminho = salvar_xlsx(relatorio, tmp_path, HOJE)
    assert caminho.name == "quadro-de-pessoal-17-12-2026.xlsx"
    aba = openpyxl.load_workbook(caminho).active
    assert aba.title == "Quadro de pessoal"
    assert aba["A1"].value == "Quadro de pessoal"
    assert [c.value for c in aba[3]] == ["Setor", "CLT", "Estágio", "PJ",
                                         "Custo", "Parte", "Desde"]
    assert aba["E4"].value == 1234.5
    assert aba["E4"].number_format == '"R$" #,##0.00'
    assert aba["F4"].value == pytest.approx(0.4)
    assert aba["G4"].value == datetime(2020, 1, 2)
    assert aba["F5"].value == "-"
    # O filtro vai até a linha do TI; o total fica de fora.
    assert aba.auto_filter.ref == "A3:G5"
    assert aba["A6"].font.bold
    assert aba["A8"].value == "Uma observação."
    assert len(aba._charts) == 1


def test_cadastro_e_holerites_do_painel():
    empresa = empresa_de_exemplo(completa=False)
    pessoas = cadastro(empresa, HOJE)
    assert len(pessoas) == 8
    assert "desligado" in pessoas.coluna("Situação")
    todos = holerites(empresa)
    assert len(todos) == sum(len(f.holerites()) for f in empresa.folhas())


def test_painel_completo(tmp_path):
    empresa = empresa_de_exemplo()
    caminho = gerar_painel(empresa, tmp_path, datetime(2026, 12, 17, 15))
    assert caminho.name == "painel-de-rh-17-12-2026.xlsx"
    planilha = openpyxl.load_workbook(caminho)
    assert planilha.sheetnames[:3] == ["Resumo", "Funcionários",
                                       "Holerites"]
    resumo = planilha["Resumo"]
    assert resumo["A1"].value == "Painel de RH: Cariri Tecnologia Ltda"
    assert resumo["A5"].value == "Funcionários ativos"
    assert resumo["B5"].value == len(empresa.funcionarios_ativos())
    # Os três gráficos do resumo.
    assert len(resumo._charts) == 3
