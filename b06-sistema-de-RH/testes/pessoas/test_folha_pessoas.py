"""A folha nas mãos do RH: gerar, aprovar e pagar."""

from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import (CompetenciaInvalida, FolhaJaAprovada,
                         PapelInvalido, TransicaoDeStatusInvalida)
from rh.folha.competencia import Competencia
from rh.folha.folha_pagamento import StatusFolha
from rh.pessoas.evento_historico import TipoEvento

MARCO = Competencia(2026, 3)


def test_gerar_guarda_o_rascunho(empresa, analista, ana):
    folha = analista.gerar_folha(MARCO)
    assert empresa.folha_de(MARCO) is folha
    assert folha.status is StatusFolha.RASCUNHO
    assert folha.gerada_por == analista.matricula
    evento = empresa.registro()[-1]
    assert evento.tipo is TipoEvento.FOLHA
    assert "Folha de 03/2026 gerada" in evento.descricao


def test_mes_futuro(analista):
    with pytest.raises(CompetenciaInvalida):
        analista.gerar_folha(Competencia(2027, 1), hoje=date(2026, 12, 17))


def test_rascunho_pode_ser_refeito(empresa, analista, ana):
    primeira = analista.gerar_folha(MARCO)
    analista.reajustar_salario(ana, Decimal("4500"))
    segunda = analista.gerar_folha(MARCO)
    assert empresa.folha_de(MARCO) is segunda is not primeira
    assert segunda.holerite_de(ana.matricula).total_proventos() == \
        Decimal("4500")


def test_aprovada_nao_e_refeita(empresa, gerente, analista, ana):
    analista.gerar_folha(MARCO)
    gerente.aprovar_folha(MARCO)
    with pytest.raises(FolhaJaAprovada):
        analista.gerar_folha(MARCO)


def test_quem_gerou_nao_aprova(gerente):
    gerente.gerar_folha(MARCO)
    with pytest.raises(PapelInvalido, match="Quem gerou"):
        gerente.aprovar_folha(MARCO)


def test_analista_nao_aprova(analista):
    assert not hasattr(analista, "aprovar_folha")


def test_folha_que_nao_existe(gerente, analista):
    with pytest.raises(CompetenciaInvalida, match="ainda não foi gerada"):
        gerente.aprovar_folha(MARCO)
    with pytest.raises(CompetenciaInvalida):
        analista.marcar_folha_como_paga(MARCO)


def test_paga_so_depois_de_aprovada(empresa, gerente, analista, ana):
    analista.gerar_folha(MARCO)
    with pytest.raises(TransicaoDeStatusInvalida):
        analista.marcar_folha_como_paga(MARCO)
    gerente.aprovar_folha(MARCO)
    analista.marcar_folha_como_paga(MARCO)
    folha = empresa.folha_de(MARCO)
    assert (folha.status, folha.aprovada_por, folha.paga_por) == (
        StatusFolha.PAGA, gerente.matricula, analista.matricula)


def test_rascunho_nao_aparece_para_o_funcionario(empresa, gerente,
                                                 analista, ana):
    analista.gerar_folha(MARCO)
    assert empresa.holerites_de(ana.matricula) == []
    assert len(empresa.holerites_de(ana.matricula,
                                    so_aprovados=False)) == 1
    gerente.aprovar_folha(MARCO)
    [holerite] = empresa.holerites_de(ana.matricula)
    assert holerite.competencia == MARCO


def test_folhas_em_ordem(empresa, analista):
    analista.gerar_folha(Competencia(2026, 5))
    analista.gerar_folha(MARCO)
    assert [f.competencia.mes for f in empresa.folhas()] == [3, 5]


# ---------------- dependentes ----------------
def test_definir_dependentes(analista, ana):
    analista.definir_dependentes(ana, 2)
    assert ana.dependentes_ir == 2
    evento = ana.historico()[-1]
    assert evento.tipo is TipoEvento.DEPENDENTES
    assert evento.descricao == "Dependentes para o IRRF: de 0 para 2"


def test_mesmo_numero_nao_registra(analista, ana):
    total = len(ana.historico())
    analista.definir_dependentes(ana, 0)
    assert len(ana.historico()) == total


def test_dependentes_negativos(analista, ana):
    with pytest.raises(ValueError):
        analista.definir_dependentes(ana, -1)


def test_promocao_mantem_os_dependentes(empresa, gerente, analista, ana):
    analista.definir_dependentes(ana, 1)
    gestora = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    assert gestora.dependentes_ir == 1
