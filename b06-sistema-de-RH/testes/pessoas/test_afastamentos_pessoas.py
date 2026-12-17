"""Atestados e afastamentos ligados às pessoas."""

from datetime import date, datetime, time, timedelta

import pytest

from rh.excecoes import (AfastamentoInvalido, FuncionarioDesligado,
                         PapelInvalido, RegistroDePontoInvalido,
                         SolicitacaoNaoEncontrada)
from rh.pessoas.evento_historico import TipoEvento
from rh.ponto.afastamento import TipoAfastamento
from rh.solicitacao import StatusSolicitacao

HOJE = date.today()
# Uma segunda-feira de pelo menos duas semanas atrás.
SEGUNDA = HOJE - timedelta(days=14 + HOJE.weekday())
TERCA = SEGUNDA + timedelta(days=1)


@pytest.fixture
def ana(ana):
    """A Ana da conftest, com o ponto controlado desde SEGUNDA."""

    ana._ponto._restaurar(SEGUNDA, [], {})
    return ana


def tipos_do_historico(funcionario):
    """Os tipos dos eventos, sem a admissão."""

    return [e.tipo for e in funcionario.historico()[1:]]


# ---------------- envio ----------------
def test_enviar_atestado(ana):
    atestado = ana.enviar_atestado(SEGUNDA, 2, " atestado.pdf ", HOJE)
    assert atestado.status is StatusSolicitacao.PENDENTE
    assert atestado.arquivo == "atestado.pdf"
    assert ana.atestados() == [atestado]
    assert tipos_do_historico(ana) == [TipoEvento.ATESTADO]
    # Pendente ainda não afasta ninguém.
    assert not ana.afastado_em(SEGUNDA)


@pytest.mark.parametrize("inicio, dias, arquivo, trecho", [
    (HOJE + timedelta(days=1), 1, "a.pdf", "depois de hoje"),
    (HOJE - timedelta(days=31), 1, "a.pdf", "em até 30 dias"),
    (HOJE, 0, "a.pdf", "pelo menos 1 dia"),
    (HOJE, 1, "  ", "arquivo"),
])
def test_atestados_recusados_no_envio(ana, inicio, dias, arquivo, trecho):
    with pytest.raises(AfastamentoInvalido, match=trecho):
        ana.enviar_atestado(inicio, dias, arquivo, HOJE)
    assert ana.atestados() == []


def test_desligado_nao_envia(analista, ana):
    analista.desligar(ana, HOJE)
    with pytest.raises(FuncionarioDesligado):
        ana.enviar_atestado(HOJE, 1, "a.pdf", HOJE)


# ---------------- validação ----------------
def test_validar_vira_afastamento_e_tira_a_falta(analista, ana):
    assert SEGUNDA in ana.faltas()
    atestado = ana.enviar_atestado(SEGUNDA, 2, "a.pdf", HOJE)
    afastamento = analista.validar_atestado(ana, atestado)
    assert atestado.status is StatusSolicitacao.APROVADA
    assert afastamento.tipo is TipoAfastamento.DOENCA
    assert afastamento.atestado is atestado
    assert afastamento.registrado_por == analista.matricula
    assert ana.afastado_em(SEGUNDA) and ana.afastado_em(TERCA)
    assert SEGUNDA not in ana.faltas() and TERCA not in ana.faltas()
    assert tipos_do_historico(ana)[-2:] == [TipoEvento.ATESTADO,
                                            TipoEvento.AFASTAMENTO]


def test_recusar_com_motivo(analista, ana):
    atestado = ana.enviar_atestado(SEGUNDA, 1, "a.pdf", HOJE)
    analista.recusar_atestado(ana, atestado, "Arquivo ilegível")
    assert atestado.motivo_recusa == "Arquivo ilegível"
    assert ana.afastamentos() == []
    assert SEGUNDA in ana.faltas()


def test_atestados_pendentes(analista, ana):
    atestado = ana.enviar_atestado(SEGUNDA, 1, "a.pdf", HOJE)
    assert analista.atestados_pendentes() == [(ana, atestado)]
    analista.validar_atestado(ana, atestado)
    assert analista.atestados_pendentes() == []


def test_ninguem_valida_o_proprio(analista):
    atestado = analista.enviar_atestado(HOJE, 1, "a.pdf", HOJE)
    with pytest.raises(PapelInvalido, match="próprio atestado"):
        analista.validar_atestado(analista, atestado)


def test_atestado_trocado_entre_pessoas(analista, gerente, ana):
    da_gerente = gerente.enviar_atestado(HOJE, 1, "a.pdf", HOJE)
    with pytest.raises(SolicitacaoNaoEncontrada):
        analista.validar_atestado(ana, da_gerente)


def test_datas_cruzadas_nao_mudam_nada(analista, ana):
    primeiro = ana.enviar_atestado(SEGUNDA, 3, "a.pdf", HOJE)
    segundo = ana.enviar_atestado(TERCA, 1, "b.pdf", HOJE)
    analista.validar_atestado(ana, primeiro)
    with pytest.raises(AfastamentoInvalido, match="se cruzam"):
        analista.validar_atestado(ana, segundo)
    assert segundo.status is StatusSolicitacao.PENDENTE
    assert len(ana.afastamentos()) == 1


# ---------------- afastamento sem atestado ----------------
def test_registrar_licenca(analista, ana):
    inicio = HOJE + timedelta(days=10)
    licenca = analista.registrar_afastamento(
        ana, TipoAfastamento.MATERNIDADE, inicio,
        inicio + timedelta(days=119))
    assert licenca.dias() == 120
    assert licenca.atestado is None
    assert ana.afastado_em(inicio + timedelta(days=60))


def test_licenca_com_datas_invertidas(analista, ana):
    with pytest.raises(AfastamentoInvalido):
        analista.registrar_afastamento(ana, TipoAfastamento.OUTRO, HOJE,
                                       HOJE - timedelta(days=1))
    assert ana.afastamentos() == []


def test_afastado_nao_bate_ponto(analista, ana):
    analista.registrar_afastamento(ana, TipoAfastamento.OUTRO, SEGUNDA,
                                   TERCA)
    with pytest.raises(RegistroDePontoInvalido, match="afastado"):
        ana.bater_ponto(datetime.combine(SEGUNDA, time(8)).astimezone())


def test_promocao_mantem_atestados_e_afastamentos(empresa, gerente,
                                                  analista, ana):
    atestado = ana.enviar_atestado(SEGUNDA, 1, "a.pdf", HOJE)
    analista.validar_atestado(ana, atestado)
    gestora = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    assert gestora.atestados() == [atestado]
    assert gestora.afastado_em(SEGUNDA)
