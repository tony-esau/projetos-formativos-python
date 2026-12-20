from datetime import date

import pytest

from rh.excecoes import CandidaturaInvalida, TransicaoDeStatusInvalida
from rh.pessoas.candidato import Candidato
from rh.recrutamento.candidatura import (FUNIL, Candidatura,
                                         EtapaSeletiva as E)

DIA = date(2026, 12, 1)


@pytest.fixture
def candidatura(joao):
    return Candidatura(joao, DIA, por=2)


def test_candidato_precisa_de_contato():
    with pytest.raises(CandidaturaInvalida, match="e-mail ou um telefone"):
        Candidato("Sem Contato", "872.146.395-64")
    assert Candidato("Com", "872.146.395-64",
                     telefone="(88) 99876-5432").papel() == "Candidato(a)"


def test_comeca_inscrita(candidatura, joao):
    assert candidatura.etapa is E.INSCRITA
    assert candidatura.candidato is joao
    assert not candidatura.interna
    assert candidatura.em_andamento()
    assert candidatura.data_inscricao == DIA
    assert str(candidatura) == "João Alves (inscrita)"


def test_caminho_completo(candidatura):
    for i, etapa in enumerate(FUNIL[1:4], start=2):
        candidatura.avancar(etapa, hoje=date(2026, 12, i))
    candidatura.avancar(E.CONTRATADA, hoje=date(2026, 12, 9))
    assert [r.etapa for r in candidatura.historico()] == list(FUNIL)
    assert not candidatura.em_andamento()
    assert candidatura.chegou_a(E.ENTREVISTA)


@pytest.mark.parametrize("etapa", [E.ENTREVISTA, E.APROVADA, E.CONTRATADA,
                                   E.INSCRITA, E.ENCERRADA])
def test_nao_pula_etapas(candidatura, etapa):
    with pytest.raises(TransicaoDeStatusInvalida):
        candidatura.avancar(etapa, hoje=DIA)


def test_reprovar_exige_o_motivo(candidatura):
    with pytest.raises(CandidaturaInvalida, match="motivo"):
        candidatura.avancar(E.REPROVADA, "  ", hoje=DIA)
    candidatura.avancar(E.REPROVADA, "Sem experiência", hoje=DIA)
    assert candidatura.historico()[-1].observacao == "Sem experiência"
    with pytest.raises(TransicaoDeStatusInvalida):
        candidatura.avancar(E.TRIAGEM, hoje=DIA)


def test_nao_volta_no_tempo(candidatura):
    with pytest.raises(CandidaturaInvalida, match="antes"):
        candidatura.avancar(E.TRIAGEM, hoje=date(2026, 11, 30))


def test_desistir_de_qualquer_etapa_em_andamento(candidatura):
    candidatura.avancar(E.TRIAGEM, hoje=DIA)
    candidatura.avancar(E.DESISTIU, hoje=DIA)
    assert candidatura.etapa is E.DESISTIU
