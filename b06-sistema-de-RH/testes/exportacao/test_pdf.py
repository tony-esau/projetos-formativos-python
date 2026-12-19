from datetime import date, datetime

import pytest

pytest.importorskip("reportlab")

from interface.exemplo import empresa_de_exemplo  # noqa: E402
from rh.exportacao.declaracao_pdf import (data_por_extenso,  # noqa: E402
                                          salvar_declaracao,
                                          texto_da_declaracao)
from rh.exportacao.holerite_pdf import (nome_da_folha,  # noqa: E402
                                        nome_do_holerite, salvar_folha,
                                        salvar_holerite)
from rh.folha.tipo_folha import TipoFolha  # noqa: E402

AGORA = datetime(2026, 12, 17, 15, 30)


@pytest.fixture(scope="module")
def empresa():
    return empresa_de_exemplo(completa=False)


@pytest.fixture
def folha(empresa):
    return empresa.folhas(TipoFolha.MENSAL)[-1]


def texto_do_pdf(caminho) -> str:
    """O texto do PDF, se o pypdf estiver instalado (é opcional)."""

    pypdf = pytest.importorskip("pypdf")
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(
        caminho).pages)


def test_nomes_dos_arquivos(folha):
    holerite = folha.holerite_de(4)
    mes = f"{folha.competencia.mes:02d}-{folha.competencia.ano}"
    assert nome_do_holerite(holerite) == f"holerite-{mes}-ana-souza.pdf"
    assert nome_da_folha(folha) == f"holerites-{mes}.pdf"


def test_holerite_em_pdf(empresa, folha, tmp_path):
    caminho = salvar_holerite(folha.holerite_de(4), empresa, tmp_path,
                              AGORA)
    assert caminho.read_bytes().startswith(b"%PDF")
    texto = texto_do_pdf(caminho)
    assert "Ana Souza" in texto and "Líquido a receber" in texto
    assert "17/12/2026 às 15:30" in texto


def test_folha_em_pdf_tem_uma_pagina_por_holerite(empresa, folha,
                                                  tmp_path):
    pypdf = pytest.importorskip("pypdf")
    caminho = salvar_folha(folha, empresa, tmp_path, AGORA)
    assert len(pypdf.PdfReader(caminho).pages) == len(folha.holerites())


def test_texto_da_declaracao(empresa):
    ana = empresa.buscar_por_matricula(4)
    texto = texto_da_declaracao(ana, incluir_salario=True)
    assert "trabalha nesta empresa desde 14/09/2020" in texto
    assert "R$ 7.800,00" in texto
    elias = empresa.buscar_por_matricula(5)       # PJ
    assert "presta serviços" in texto_da_declaracao(elias, False)
    gustavo = empresa.buscar_por_matricula(7)     # desligado
    texto = texto_da_declaracao(gustavo, incluir_salario=True)
    assert "trabalhou nesta empresa de" in texto
    assert "R$" not in texto


def test_data_por_extenso():
    assert data_por_extenso(date(2026, 3, 1)) == "1 de março de 2026"


def test_declaracao_em_pdf(empresa, tmp_path):
    ana = empresa.buscar_por_matricula(4)
    davi = empresa.buscar_por_matricula(2)
    caminho = salvar_declaracao(ana, empresa, tmp_path, False, davi, AGORA)
    assert caminho.name == "declaracao-de-vinculo-ana-souza-17-12-2026.pdf"
    texto = texto_do_pdf(caminho)
    assert "DECLARAÇÃO DE VÍNCULO" in texto and "Davi Melo" in texto
    assert "17 de dezembro de 2026" in texto


def test_termo_de_rescisao(tmp_path):
    from rh.exportacao.rescisao_pdf import nome_de_arquivo, salvar_termo
    from rh.folha.rescisao import MotivoRescisao

    empresa = empresa_de_exemplo(completa=False)
    bruno = empresa.buscar_por_matricula(3)
    rescisao = empresa.buscar_por_matricula(2).rescindir(
        bruno, date(2026, 12, 10), MotivoRescisao.SEM_JUSTA_CAUSA)
    assert nome_de_arquivo(bruno, rescisao) == \
        "rescisao-bruno-reis-10-12-2026.pdf"
    caminho = salvar_termo(bruno, rescisao, empresa, tmp_path, AGORA)
    assert caminho.read_bytes().startswith(b"%PDF")
    pypdf = pytest.importorskip("pypdf")
    leitor = pypdf.PdfReader(caminho)
    assert len(leitor.pages) == 1          # cabe numa página
    texto = leitor.pages[0].extract_text()
    assert "Termo de rescisão do contrato" in texto
    assert "Aviso prévio indenizado" in texto and "Multa de 40%" in texto
