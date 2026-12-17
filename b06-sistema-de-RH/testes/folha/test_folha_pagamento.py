from datetime import date
from decimal import Decimal as D

import pytest

from rh.excecoes import FolhaJaAprovada, TransicaoDeStatusInvalida
from rh.folha.competencia import Competencia
from rh.folha.folha_pagamento import FolhaDePagamento, StatusFolha

MARCO = Competencia(2026, 3)


@pytest.fixture
def folha(empresa, carla, davi, ana):
    return FolhaDePagamento.gerar(empresa, MARCO)


def test_um_holerite_por_quem_trabalhou(folha):
    assert [h.matricula for h in folha.holerites()] == [1, 2, 3]
    assert folha.holerite_de(3).nome == "Ana Souza"
    assert folha.holerite_de(99) is None
    assert str(folha) == "Folha de 03/2026 · Rascunho · 3 holerite(s)"


def test_desligado_antes_do_mes_fica_de_fora(empresa, davi, ana):
    davi.desligar(ana, date(2026, 2, 27))
    folha = FolhaDePagamento.gerar(empresa, MARCO)
    assert folha.holerite_de(ana.matricula) is None


def test_totais(folha):
    assert folha.total_proventos() == D("17700")
    assert folha.total_liquido() == \
        folha.total_proventos() - folha.total_descontos()
    assert folha.total_por_setor() == {"RH": D("13700"), "TI": D("4000")}


def test_caminho_do_status(folha):
    folha.aprovar(por=1)
    assert folha.status is StatusFolha.APROVADA
    assert folha.aprovada_por == 1
    folha.marcar_como_paga(por=2)
    assert folha.status is StatusFolha.PAGA


@pytest.mark.parametrize("passos", [["paga"], ["aprovar", "aprovar"],
                                    ["aprovar", "paga", "aprovar"]])
def test_caminhos_proibidos(folha, passos):
    acoes = {"aprovar": folha.aprovar, "paga": folha.marcar_como_paga}
    for passo in passos[:-1]:
        acoes[passo]()
    with pytest.raises(TransicaoDeStatusInvalida):
        acoes[passos[-1]]()


def test_so_rascunho_pode_ser_refeito(folha):
    folha.conferir_rascunho()
    folha.aprovar()
    with pytest.raises(FolhaJaAprovada):
        folha.conferir_rascunho()
