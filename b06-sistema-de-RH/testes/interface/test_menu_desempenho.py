from datetime import date, timedelta

import pytest

from interface import menu_desempenho, menu_funcionario, menu_rh
from interface.menu import opcoes_de
from interface.exemplo import empresa_de_exemplo
from rh.desempenho.meta import StatusMeta
from rh.excecoes import AvaliacaoInvalida

HOJE = date.today()


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


@pytest.fixture
def ana(empresa):
    """A gestora de TI: lidera o Elias e a Helena."""

    return empresa.buscar_por_matricula(4)


@pytest.fixture
def carla(empresa):
    return empresa.buscar_por_matricula(1)


def test_meu_desempenho(empresa, capsys):
    menu_desempenho.mostrar_desempenho(empresa.buscar_por_matricula(5),
                                       empresa)
    saida = capsys.readouterr().out
    assert "4 (Acima do esperado)" in saida
    assert "Ana Souza" in saida            # o nome de quem avaliou
    assert "Atrasada" in saida             # a meta da API venceu


def test_avaliar_pela_interface(digitar, ana, empresa):
    helena = empresa.buscar_por_matricula(8)
    digitar("2", "4", "")                  # Helena, nota 4, sem comentário
    menu_desempenho.avaliar(ana)
    assert helena.avaliacao_do_ano(HOJE.year).nota == 4


def test_nota_5_pede_comentario(digitar, ana, empresa):
    helena = empresa.buscar_por_matricula(8)
    digitar("2", "5", "Liderou a migração")
    menu_desempenho.avaliar(ana)
    assert helena.avaliacao_do_ano(HOJE.year).comentario == \
        "Liderou a migração"


def test_avaliar_de_novo_no_mesmo_ano(digitar, ana):
    digitar("1", "3", "")                  # o Elias já foi avaliado
    with pytest.raises(AvaliacaoInvalida):
        menu_desempenho.avaliar(ana)


def test_definir_e_concluir_meta(digitar, ana, empresa):
    helena = empresa.buscar_por_matricula(8)
    prazo = (HOJE + timedelta(days=60)).strftime("%d/%m/%Y")
    digitar("2", "Escrever os testes do módulo", prazo)
    menu_desempenho.definir_meta(ana)
    assert len(helena.metas_em_andamento()) == 2
    # As metas aparecem pelo prazo: a atrasada do Elias vem primeiro.
    digitar("1", "s")
    menu_desempenho.concluir_meta(ana)
    elias = empresa.buscar_por_matricula(5)
    assert elias.metas()[0].status is StatusMeta.ATINGIDA


def test_falta_avaliar(ana, capsys):
    menu_desempenho.falta_avaliar(ana)
    saida = capsys.readouterr().out
    assert "Helena Rocha" in saida and "Elias Nunes" not in saida


def test_registrar_treinamento(digitar, empresa):
    davi = empresa.buscar_por_matricula(2)
    digitar("3", "Excel avançado", "12", "")
    menu_rh.registrar_treinamento(empresa, davi)
    bruno = empresa.buscar_por_matricula(3)
    assert bruno.treinamentos()[-1].nome == "Excel avançado"


def test_gerente_avalia_pelo_menu_de_desempenho(digitar, empresa, carla,
                                                capsys):
    # Opção 3: avaliar; 2: o Bruno (depois do Davi); nota 3; Enter;
    # Enter para continuar; 0 para voltar.
    digitar("3", "2", "3", "", "", "0")
    menu_rh.menu_desempenho(empresa, carla, lambda: None)
    assert empresa.buscar_por_matricula(3).avaliacao_do_ano(HOJE.year)
    assert "sem gestor ou gestor" in capsys.readouterr().out


def test_analista_nao_ve_as_opcoes_de_avaliar(digitar, empresa, capsys):
    digitar("0")
    menu_rh.menu_desempenho(empresa, empresa.buscar_por_matricula(2),
                            lambda: None)
    assert "Avaliar" not in capsys.readouterr().out


def test_gestor_tem_o_submenu_da_equipe(ana, empresa):
    textos = [o.texto for o in opcoes_de(
        menu_funcionario.opcoes_do_funcionario(ana, empresa=empresa))]
    assert "Minha equipe" in textos and "Desempenho e vagas" in textos
    assert "Decidir férias da equipe" not in textos


def test_submenu_da_equipe(digitar, ana, empresa, capsys):
    digitar("7", "", "0")                  # quem falta avaliar
    menu_funcionario.menu_equipe(ana, empresa)
    assert "SEM AVALIAÇÃO" in capsys.readouterr().out
