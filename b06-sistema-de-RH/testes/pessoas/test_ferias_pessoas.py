"""Férias ligadas às pessoas: pedir, cancelar, aprovar e recusar."""

from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import (FuncionarioDesligado, PapelInvalido,
                         SolicitacaoNaoEncontrada)
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.gestor import Gestor
from rh.solicitacao import StatusSolicitacao

HOJE = date(2026, 12, 16)
SEGUNDA = date(2027, 1, 4)
CPF_BRUNO = "987.654.321-00"


@pytest.fixture
def bruno(empresa, analista):
    """Colega da Ana no Financeiro, admitido em 2022."""

    return analista.admitir("Bruno Reis", CPF_BRUNO,
                            empresa.buscar_cargo("Analista"),
                            empresa.buscar_setor("Financeiro"),
                            Decimal("4200"), date(2022, 8, 1))


@pytest.fixture
def gestora(empresa, gerente, ana):
    """A Ana promovida a gestora do Financeiro."""

    return gerente.promover_a_gestor(ana,
                                     empresa.buscar_setor("Financeiro"))


def ultimo(funcionario):
    """O evento mais recente do histórico."""

    return funcionario.historico()[-1]


# ---------------- o próprio funcionário ----------------
def test_pedir_ferias_fica_no_historico(ana):
    pedido = ana.solicitar_ferias(SEGUNDA, 20, HOJE)
    assert pedido.status is StatusSolicitacao.PENDENTE
    assert ana.solicitacoes_ferias() == [pedido]
    assert ana.saldo_ferias(HOJE) == 40
    assert ultimo(ana).tipo is TipoEvento.FERIAS
    assert ultimo(ana).registrado_por == ana.matricula


def test_cancelar_o_proprio_pedido(ana):
    pedido = ana.solicitar_ferias(SEGUNDA, 20, HOJE)
    ana.cancelar_ferias(pedido, HOJE)
    assert pedido.status is StatusSolicitacao.CANCELADA
    assert ana.saldo_ferias(HOJE) == 60
    assert ultimo(ana).descricao.startswith("Férias canceladas")


def test_nao_cancela_pedido_de_outra_pessoa(ana, bruno):
    pedido = bruno.solicitar_ferias(SEGUNDA, 20, HOJE)
    with pytest.raises(SolicitacaoNaoEncontrada):
        ana.cancelar_ferias(pedido, HOJE)


def test_desligado_nao_pede_ferias(analista, ana):
    analista.desligar(ana, HOJE)
    with pytest.raises(FuncionarioDesligado):
        ana.solicitar_ferias(SEGUNDA, 20, HOJE)


def test_desligamento_cancela_ferias_futuras(analista, ana):
    pedido = ana.solicitar_ferias(SEGUNDA, 20, HOJE)
    analista.desligar(ana, HOJE)
    assert pedido.status is StatusSolicitacao.CANCELADA
    assert pedido.decidido_por == analista.matricula
    tipos = [e.tipo for e in ana.historico()[-2:]]
    assert tipos == [TipoEvento.FERIAS, TipoEvento.DESLIGAMENTO]


def test_em_ferias(gestora, bruno):
    pedido = bruno.solicitar_ferias(SEGUNDA, 20, HOJE)
    gestora.aprovar_ferias(bruno, pedido)
    assert bruno.em_ferias(date(2027, 1, 10))
    assert not bruno.em_ferias(date(2027, 2, 10))


# ---------------- o gestor decide pela equipe ----------------
def test_gestor_ve_os_pendentes_da_equipe(gestora, bruno):
    pedido = bruno.solicitar_ferias(SEGUNDA, 20, HOJE)
    assert gestora.ferias_pendentes() == [(bruno, pedido)]


def test_gestor_aprova(gestora, bruno):
    pedido = bruno.solicitar_ferias(SEGUNDA, 20, HOJE)
    gestora.aprovar_ferias(bruno, pedido)
    assert pedido.status is StatusSolicitacao.APROVADA
    assert pedido.decidido_por == gestora.matricula
    assert ultimo(bruno).descricao.startswith("Férias aprovadas")
    assert gestora.ferias_pendentes() == []


def test_gestor_recusa_com_motivo(gestora, bruno):
    pedido = bruno.solicitar_ferias(SEGUNDA, 20, HOJE)
    gestora.recusar_ferias(bruno, pedido, "Fechamento do ano")
    assert pedido.status is StatusSolicitacao.RECUSADA
    assert "Motivo: Fechamento do ano" in ultimo(bruno).descricao
    assert bruno.saldo_ferias(HOJE) > 0


def test_gestor_nao_decide_fora_da_equipe(empresa, gestora, analista):
    pedido = analista.solicitar_ferias(SEGUNDA, 20, HOJE)
    with pytest.raises(PapelInvalido, match="não é da equipe"):
        gestora.aprovar_ferias(analista, pedido)
    assert pedido.status is StatusSolicitacao.PENDENTE


def test_pedido_trocado_entre_pessoas(gestora, bruno, analista):
    pedido_do_analista = analista.solicitar_ferias(SEGUNDA, 20, HOJE)
    with pytest.raises(SolicitacaoNaoEncontrada):
        gestora.aprovar_ferias(bruno, pedido_do_analista)


# ---------------- o gerente de RH decide por quem não tem gestor ----
def test_gerente_decide_quem_nao_tem_gestor(gerente, analista, ana):
    pedido_ana = ana.solicitar_ferias(SEGUNDA, 20, HOJE)
    pedido_davi = analista.solicitar_ferias(SEGUNDA, 20, HOJE)
    pendentes = gerente.ferias_pendentes()
    assert (ana, pedido_ana) in pendentes
    assert (analista, pedido_davi) in pendentes
    gerente.aprovar_ferias(ana, pedido_ana)
    assert pedido_ana.decidido_por == gerente.matricula


def test_gerente_nao_passa_por_cima_do_gestor(gerente, gestora, bruno):
    pedido = bruno.solicitar_ferias(SEGUNDA, 20, HOJE)
    assert gerente.ferias_pendentes() == []
    with pytest.raises(PapelInvalido, match="gestor do setor"):
        gerente.aprovar_ferias(bruno, pedido)


def test_ferias_do_gestor_vao_para_o_gerente(gerente, gestora):
    pedido = gestora.solicitar_ferias(SEGUNDA, 20, HOJE)
    assert gerente.ferias_pendentes() == [(gestora, pedido)]
    gerente.recusar_ferias(gestora, pedido, "Sem substituto")
    assert pedido.status is StatusSolicitacao.RECUSADA


def test_ninguem_decide_as_proprias_ferias(gerente):
    pedido = gerente.solicitar_ferias(SEGUNDA, 20, HOJE)
    assert gerente.ferias_pendentes() == []
    with pytest.raises(PapelInvalido, match="próprias férias"):
        gerente.aprovar_ferias(gerente, pedido)


# ---------------- promoção ----------------
def test_promocao_mantem_ferias_e_senha(empresa, gerente, ana):
    ana.definir_senha("segredo1")
    pedido = ana.solicitar_ferias(SEGUNDA, 20, HOJE)
    gestora = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    assert isinstance(gestora, Gestor)
    assert gestora.solicitacoes_ferias() == [pedido]
    assert gestora.confere_senha("segredo1")
