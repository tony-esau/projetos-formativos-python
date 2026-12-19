import builtins

import pytest

from interface import documentos, menu_folha
from interface.exemplo import empresa_de_exemplo
from rh.folha.tipo_folha import TipoFolha
from rh.relatorios.relatorios_rh import RelatoriosRH


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


def test_exportar_em_csv(digitar, empresa, tmp_path, capsys):
    digitar("2", "n")            # CSV, sem abrir a pasta
    documentos.exportar_relatorio(RelatoriosRH(empresa).quadro_de_pessoal(),
                                  tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.suffix == ".csv"
    assert "Arquivo salvo" in capsys.readouterr().out


def test_exportar_no_excel(digitar, empresa, tmp_path):
    pytest.importorskip("openpyxl")
    digitar("1", "n")
    documentos.exportar_relatorio(RelatoriosRH(empresa).quadro_de_pessoal(),
                                  tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.suffix == ".xlsx"


def test_sem_a_biblioteca_avisa_o_que_instalar(digitar, empresa, tmp_path,
                                               monkeypatch, capsys):
    importar = builtins.__import__

    def sem_openpyxl(nome, *args, **kwargs):
        """Finge que o openpyxl não está instalado."""

        if nome.startswith("rh.exportacao.excel"):
            raise ModuleNotFoundError("sem openpyxl", name="openpyxl")
        return importar(nome, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", sem_openpyxl)
    digitar("1")
    documentos.exportar_relatorio(RelatoriosRH(empresa).quadro_de_pessoal(),
                                  tmp_path)
    saida = capsys.readouterr().out
    assert "falta a biblioteca openpyxl" in saida
    assert "pip install -r requirements.txt" in saida
    assert list(tmp_path.iterdir()) == []


def test_holerite_em_pdf_pela_tela(digitar, empresa, tmp_path):
    pytest.importorskip("reportlab")
    holerite = empresa.folhas(TipoFolha.MENSAL)[-1].holerite_de(3)
    digitar("s", "n")
    documentos.oferecer_pdf_do_holerite(holerite, empresa, tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.name.endswith("-bruno-reis.pdf")


def test_folha_em_pdf_pela_tela(digitar, empresa, tmp_path, monkeypatch):
    pytest.importorskip("reportlab")

    def gerar(folha, empresa):
        """Gera na pasta temporária, e não em dados/."""

        documentos.folha_em_pdf(folha, empresa, tmp_path)

    monkeypatch.setattr(menu_folha, "folha_em_pdf", gerar)
    digitar("1", "n")            # a primeira folha
    menu_folha.holerites_em_pdf(empresa)
    assert [a.suffix for a in tmp_path.iterdir()] == [".pdf"]


def test_declaracao_pela_tela(digitar, empresa, tmp_path, capsys):
    pytest.importorskip("reportlab")
    ana = empresa.buscar_por_matricula(4)
    digitar("s", "n")            # com o salário
    documentos.declaracao_de_vinculo(ana, empresa, pasta=tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.name.startswith("declaracao-de-vinculo-ana-souza-")
    assert "Declaração salva" in capsys.readouterr().out


def test_declaracao_de_desligado_nao_pergunta_o_salario(digitar, empresa,
                                                        tmp_path):
    pytest.importorskip("reportlab")
    digitar("n")                 # só pergunta se abre a pasta
    documentos.declaracao_de_vinculo(empresa.buscar_por_matricula(7),
                                     empresa, pasta=tmp_path)
    assert len(list(tmp_path.iterdir())) == 1


def test_painel_pela_tela(digitar, empresa, tmp_path, capsys):
    pytest.importorskip("openpyxl")
    digitar("n")
    documentos.painel_no_excel(empresa, tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.name.startswith("painel-de-rh-")
    assert "Painel salvo" in capsys.readouterr().out


def test_abrir_a_pasta_chama_o_programa_do_sistema(digitar, tmp_path,
                                                   monkeypatch):
    chamadas = []
    monkeypatch.setattr(documentos.sys, "platform", "linux")
    monkeypatch.setattr(documentos.subprocess, "Popen",
                        lambda comando, **_: chamadas.append(comando))
    digitar("s")
    documentos.arquivo_pronto(tmp_path / "x.pdf", "PDF salvo")
    assert chamadas == [["xdg-open", str(tmp_path)]]


def test_sem_programa_para_abrir_avisa(digitar, tmp_path, monkeypatch,
                                       capsys):
    def falhar(comando, **_):
        """Finge que o xdg-open não existe."""

        raise FileNotFoundError(comando[0])

    monkeypatch.setattr(documentos.sys, "platform", "linux")
    monkeypatch.setattr(documentos.subprocess, "Popen", falhar)
    digitar("s")
    documentos.arquivo_pronto(tmp_path / "x.pdf", "PDF salvo")
    saida = capsys.readouterr().out
    assert "PDF salvo: x.pdf" in saida and str(tmp_path) in saida
    assert "Não deu para abrir a pasta" in saida


def test_caminho_comprido_nao_quebra(digitar, tmp_path, monkeypatch,
                                     capsys):
    """No Windows, a pasta temporária tem hífens ('pytest-of-tonye'), e
    o caminho era quebrado no meio, como uma frase."""

    pasta = tmp_path / "pasta-com-um-nome-bem-comprido" / "e-mais-hifens"
    monkeypatch.setenv("COLUMNS", "64")
    digitar("n")
    documentos.arquivo_pronto(pasta / "x.pdf", "PDF salvo")
    assert f"    {pasta}\n" in capsys.readouterr().out
