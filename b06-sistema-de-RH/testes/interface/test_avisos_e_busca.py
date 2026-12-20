"""Avisos lidos e busca de funcionário pelo nome."""

from datetime import date

import pytest

from interface import menu_avisos, menu_rh
from interface.exemplo import empresa_de_exemplo
from rh.armazenamento.json_empresa import carregar, salvar
from rh.rotinas.agendador import AgendadorRotinas
from rh.rotinas.alerta import TipoAlerta
from rh.texto import normalizar


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


def avisos_de(empresa, matricula):
    """Os avisos que a pessoa vê agora."""

    alertas = AgendadorRotinas(empresa).executar(date.today())
    return AgendadorRotinas.visiveis_para(
        empresa.buscar_por_matricula(matricula), alertas)


# ---------------- avisos lidos ----------------
def test_novidade_some_depois_de_lida(empresa, capsys):
    elias = empresa.buscar_por_matricula(5)
    antes = avisos_de(empresa, 5)
    assert TipoAlerta.NOVA_AVALIACAO in [a.tipo for a in antes]
    menu_avisos.mostrar_avisos(antes, elias)
    depois = [a.tipo for a in avisos_de(empresa, 5)]
    assert TipoAlerta.NOVA_AVALIACAO not in depois
    # A pendência continua: só some quando é resolvida.
    assert TipoAlerta.META_ATRASADA in depois


def test_sem_usuario_nada_e_marcado(empresa):
    menu_avisos.mostrar_avisos(avisos_de(empresa, 5))
    assert empresa.buscar_por_matricula(5).avisos_lidos() == set()


def test_esquecer_os_avisos_que_ja_sairam(empresa):
    elias = empresa.buscar_por_matricula(5)
    elias.marcar_como_lidos({"VELHO:já saiu", "NOVO:ainda vale"})
    elias.esquecer_avisos_antigos({"NOVO:ainda vale", "OUTRO:x"})
    assert elias.avisos_lidos() == {"NOVO:ainda vale"}


def test_avisos_lidos_e_horas_pagas_voltam_do_arquivo(empresa, tmp_path):
    elias = empresa.buscar_por_matricula(5)
    menu_avisos.mostrar_avisos(avisos_de(empresa, 5), elias)
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    lida = carregar(arquivo)
    assert lida.buscar_por_matricula(5).avisos_lidos() == \
        elias.avisos_lidos()
    helena = empresa.buscar_por_matricula(8)
    assert lida.buscar_por_matricula(8).horas_pagas() == \
        helena.horas_pagas()


# ---------------- busca pelo nome ----------------
@pytest.mark.parametrize("texto, esperado", [
    ("  José ÁVILA ", "jose avila"), ("Fernanda", "fernanda"),
    ("ação", "acao"),
])
def test_normalizar(texto, esperado):
    assert normalizar(texto) == esperado


def test_buscar_por_nome(empresa):
    assert [f.nome for f in empresa.buscar_por_nome("FERN")] == \
        ["Fernanda Alves"]
    # O Gustavo foi desligado: só aparece se pedir todos.
    assert empresa.buscar_por_nome("gustavo") == []
    assert len(empresa.buscar_por_nome("gustavo", so_ativos=False)) == 1
    assert empresa.buscar_por_nome("   ") == []


def test_escolher_pelo_nome(digitar, empresa):
    digitar("helena")
    assert menu_rh.escolher_funcionario(empresa).nome == "Helena Rocha"


def test_nome_com_mais_de_uma_pessoa(digitar, empresa):
    # "li" está em Carla Lima e em Elias Nunes: aparece a lista.
    digitar("li", "2")
    assert menu_rh.escolher_funcionario(empresa).nome == "Elias Nunes"


def test_nome_que_nao_existe_pergunta_de_novo(digitar, empresa, capsys):
    digitar("zé ninguém", "3")
    assert menu_rh.escolher_funcionario(empresa).matricula == 3
    assert "Ninguém ativo" in capsys.readouterr().out


def test_zero_cancela(digitar, empresa):
    digitar("0")
    assert menu_rh.escolher_funcionario(empresa) is None
