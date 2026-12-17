from datetime import date

import pytest

from rh.excecoes import FeriasSemSaldo, PeriodoDeFeriasInvalido
from rh.ferias.controle_ferias import ControleFerias
from rh.solicitacao import StatusSolicitacao

HOJE = date(2026, 12, 16)          # uma quarta-feira
SEGUNDA = date(2027, 1, 4)


@pytest.fixture
def controle():
    # Admitida em 10/03/2024: em 16/12/2026, tem dois períodos completos.
    return ControleFerias(date(2024, 3, 10))


def test_primeiro_ano_sem_ferias():
    controle = ControleFerias(date(2026, 6, 1))
    assert controle.saldo(HOJE) == 0
    with pytest.raises(FeriasSemSaldo):
        controle.solicitar(SEGUNDA, 10, HOJE)


def test_periodos_completos_ate_hoje(controle):
    assert controle.saldo(HOJE) == 60
    assert [p.inicio for p in controle.periodos()] == [
        date(2024, 3, 10), date(2025, 3, 10)]


def test_periodo_completa_no_aniversario_da_admissao(controle):
    assert len(ControleFerias(date(2024, 3, 10)).periodos()) == 0
    controle.atualizar_periodos(date(2025, 3, 9))
    assert len(controle.periodos()) == 0
    controle.atualizar_periodos(date(2025, 3, 10))
    assert len(controle.periodos()) == 1


def test_atualizar_de_novo_nao_duplica(controle):
    controle.atualizar_periodos(HOJE)
    controle.atualizar_periodos(HOJE)
    assert len(controle.periodos()) == 2


def test_pedido_usa_o_periodo_mais_antigo(controle):
    pedido = controle.solicitar(SEGUNDA, 20, HOJE)
    assert pedido.status is StatusSolicitacao.PENDENTE
    assert pedido.periodo.inicio == date(2024, 3, 10)
    assert pedido.fim() == date(2027, 1, 23)
    assert controle.saldo(HOJE) == 40


def test_pedido_maior_que_o_periodo_mais_antigo(controle):
    with pytest.raises(FeriasSemSaldo, match="só 30 dias"):
        controle.solicitar(SEGUNDA, 31, HOJE)


def test_terminado_o_primeiro_periodo_passa_para_o_segundo(controle):
    controle.solicitar(SEGUNDA, 30, HOJE)
    segundo = controle.solicitar(date(2027, 3, 1), 30, HOJE)
    assert segundo.periodo.inicio == date(2025, 3, 10)
    assert controle.saldo(HOJE) == 0


@pytest.mark.parametrize("inicio, trecho", [
    (date(2026, 12, 15), "passado"),
    (date(2027, 1, 8), "sexta"),
    (date(2027, 1, 9), "sexta"),
])
def test_datas_invalidas(controle, inicio, trecho):
    with pytest.raises(PeriodoDeFeriasInvalido, match=trecho):
        controle.solicitar(inicio, 20, HOJE)


def test_pedidos_nao_podem_se_cruzar(controle):
    controle.solicitar(SEGUNDA, 15, HOJE)
    with pytest.raises(PeriodoDeFeriasInvalido, match="se cruzam"):
        controle.solicitar(date(2027, 1, 11), 15, HOJE)


def test_cancelado_libera_as_datas_e_os_dias(controle):
    pedido = controle.solicitar(SEGUNDA, 15, HOJE)
    pedido.cancelar(hoje=HOJE)
    controle.solicitar(SEGUNDA, 30, HOJE)
    assert controle.saldo(HOJE) == 30


def test_ferias_aprovadas_que_ja_comecaram(controle):
    pedido = controle.solicitar(SEGUNDA, 20, HOJE)
    pedido.aprovar()
    with pytest.raises(PeriodoDeFeriasInvalido, match="já começaram"):
        pedido.cancelar(hoje=date(2027, 1, 5))
    pedido.cancelar(hoje=date(2027, 1, 3))


def test_em_ferias_so_conta_as_aprovadas(controle):
    pedido = controle.solicitar(SEGUNDA, 20, HOJE)
    assert not controle.em_ferias(date(2027, 1, 10))
    pedido.aprovar()
    assert controle.em_ferias(date(2027, 1, 10))
    assert not controle.em_ferias(date(2027, 1, 24))


def test_solicitacoes_em_ordem_de_inicio(controle):
    controle.solicitar(date(2027, 3, 1), 15, HOJE)
    controle.solicitar(SEGUNDA, 15, HOJE)
    inicios = [s.inicio for s in controle.solicitacoes()]
    assert inicios == [SEGUNDA, date(2027, 3, 1)]


def test_a_vencer_e_vencidos(controle):
    # O 1º período venceu em 09/03/2026; o 2º vence em 09/03/2027.
    assert [p.inicio.year for p in controle.vencidos(HOJE)] == [2024]
    assert controle.a_vencer(HOJE, aviso_dias=60) == []
    assert [p.inicio.year for p in controle.a_vencer(HOJE, 90)] == [2025]


def test_solicitacao_em_texto(controle):
    pedido = controle.solicitar(SEGUNDA, 20, HOJE)
    assert str(pedido) == "04/01/2027 a 23/01/2027 (20 dias) · Pendente"
