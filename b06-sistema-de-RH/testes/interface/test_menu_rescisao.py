from datetime import date

import pytest

from interface import menu_rh
from interface.exemplo import empresa_de_exemplo
from rh.folha.rescisao import MotivoRescisao


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


def test_desligar_mostra_a_previa_e_confirma(digitar, empresa, capsys):
    davi = empresa.buscar_por_matricula(2)
    # Bruno, data, sem justa causa, aviso indenizado, confirma, sem PDF.
    digitar("3", "10/12/2026", "1", "s", "s", "n")
    menu_rh.desligar(empresa, davi)
    bruno = empresa.buscar_por_matricula(3)
    assert not bruno.ativo
    assert bruno.rescisao.motivo is MotivoRescisao.SEM_JUSTA_CAUSA
    saida = capsys.readouterr().out
    assert "DISPENSA SEM JUSTA CAUSA" in saida
    assert "Aviso prévio indenizado" in saida and "Multa de 40%" in saida
    assert "foi desligado(a)" in saida


def test_desistir_na_previa_nao_desliga(digitar, empresa):
    digitar("3", "10/12/2026", "2", "n")   # pedido de demissão, desiste
    menu_rh.desligar(empresa, empresa.buscar_por_matricula(2))
    assert empresa.buscar_por_matricula(3).ativo


def test_pj_nao_pergunta_do_aviso(digitar, empresa):
    digitar("5", "10/12/2026", "1", "s", "n")  # Elias, PJ
    menu_rh.desligar(empresa, empresa.buscar_por_matricula(2))
    assert not empresa.buscar_por_matricula(5).ativo


def test_ver_rescisao(digitar, empresa, capsys):
    davi = empresa.buscar_por_matricula(2)
    davi.rescindir(empresa.buscar_por_matricula(3), date(2026, 12, 10),
                   MotivoRescisao.PEDIDO_DE_DEMISSAO)
    digitar("1", "n")
    menu_rh.ver_rescisao(empresa)
    saida = capsys.readouterr().out
    assert "Bruno Reis, matrícula 3: Pedido de demissão" in saida
    assert "PEDIDO DE DEMISSÃO" in saida


def test_termo_pela_tela(digitar, empresa, tmp_path, monkeypatch):
    pytest.importorskip("reportlab")
    from interface import documentos

    monkeypatch.setattr(documentos, "PASTA_DOCUMENTOS", tmp_path)
    bruno = empresa.buscar_por_matricula(3)
    empresa.buscar_por_matricula(2).rescindir(bruno, date(2026, 12, 10),
                                              MotivoRescisao.JUSTA_CAUSA)
    digitar("n")                 # não abre a pasta
    documentos.termo_de_rescisao(bruno, empresa, tmp_path)
    [arquivo] = tmp_path.iterdir()
    assert arquivo.name.startswith("rescisao-bruno-reis-")
