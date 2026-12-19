"""A interface depois da revisão final: grupos, cabeçalho e avisos."""

from decimal import Decimal

import pytest

from interface import menu_folha, menu_funcionario, menu_rh, tela
from interface.menu import Secao, opcoes_de
from interface.exemplo import empresa_de_exemplo
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


def test_menu_pessoal_agrupado(empresa):
    bruno = empresa.buscar_por_matricula(3)
    itens = menu_funcionario.opcoes_do_funcionario(bruno, [], empresa)
    assert [o.texto for o in opcoes_de(itens)] == [
        "Avisos (nenhum)", "Bater ponto", "Meu ponto e banco de horas",
        "Férias", "Atestados e afastamentos", "Salário e benefícios",
        "Desempenho e vagas", "Meus dados"]
    # Entre as opções, os títulos dos grupos.
    assert [i.titulo for i in itens if isinstance(i, Secao)] == [
        "Dia a dia", "Pedidos", "Salário e carreira", "Conta"]


def test_submenu_de_ferias(digitar, empresa, capsys):
    bruno = empresa.buscar_por_matricula(3)
    opcoes = opcoes_de(
        menu_funcionario.opcoes_do_funcionario(bruno, empresa=empresa))
    ferias = next(o for o in opcoes if o.texto == "Férias")
    digitar("0")
    ferias.acao()
    assert "Pedir férias" in capsys.readouterr().out


def test_cabecalho_com_subtitulo(capsys):
    tela.cabecalho("Título", "Empresa · qui 17/12/2026")
    linhas = capsys.readouterr().out.splitlines()
    # O subtítulo fica à direita, na barra do sistema; o título, embaixo.
    assert "SISTEMA DE RH" in linhas[0]
    assert linhas[0].rstrip().endswith("Empresa · qui 17/12/2026")
    assert linhas[2].strip() == "Título"


def test_subtitulo_no_menu_principal(digitar, empresa, capsys):
    digitar("0")
    menu_funcionario.menu_funcionario(empresa.buscar_por_matricula(3),
                                      lambda: None, [], empresa)
    assert "Cariri Tecnologia Ltda    " in capsys.readouterr().out


# ---------------- aviso da gerente que gera a folha ----------------
def test_analista_gera_sem_aviso(empresa):
    davi = empresa.buscar_por_matricula(2)
    assert menu_folha.aviso_de_quem_gera(davi, empresa) == ""


def test_unica_gerente_recebe_o_aviso_forte(empresa):
    carla = empresa.buscar_por_matricula(1)
    assert "única gerente" in menu_folha.aviso_de_quem_gera(carla, empresa)


def test_com_outra_gerente_o_aviso_diz_quem_aprova(empresa):
    carla = empresa.buscar_por_matricula(1)
    outra = GerenteRH(empresa, "Rita Melo", "650.384.917-66", 50,
                      carla.cargo, carla.setor, Decimal("9000"))
    empresa.adicionar_funcionario(outra)
    assert "aprovação de Rita Melo" in menu_folha.aviso_de_quem_gera(
        carla, empresa)


def test_gerente_desiste_de_gerar(digitar, empresa, capsys):
    carla = empresa.buscar_por_matricula(1)
    folhas = len(empresa.folhas())
    digitar("n")
    menu_folha.gerar_folha(carla, empresa)
    assert len(empresa.folhas()) == folhas
    assert "Atenção" in capsys.readouterr().out


# ---------------- promoção a analista pela interface ----------------
def test_promover_a_analista_pela_interface(digitar, empresa):
    carla = empresa.buscar_por_matricula(1)
    # Os comuns ativos: Bruno, Elias, Fernanda, Helena.
    digitar("1", "s")
    menu_rh.promover_a_analista(empresa, carla)
    assert isinstance(empresa.buscar_por_matricula(3), AnalistaRH)
