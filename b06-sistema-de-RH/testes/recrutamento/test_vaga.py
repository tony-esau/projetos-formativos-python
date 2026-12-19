from datetime import date

import pytest

from rh.excecoes import (CandidaturaDuplicada, CandidaturaInvalida,
                         TransicaoDeStatusInvalida, VagaFechada)
from rh.recrutamento.candidatura import Candidatura, EtapaSeletiva as E
from rh.recrutamento.vaga import StatusVaga, Vaga

DIA = date(2026, 12, 1)


def test_vaga_nasce_solicitada(cargo, setor, joao):
    vaga = Vaga(7, cargo, setor, " Cuidar das APIs ", False, DIA, 4)
    assert vaga.status is StatusVaga.SOLICITADA
    assert vaga.descricao == "Cuidar das APIs"
    assert str(vaga) == ("Vaga 7: Desenvolvedor no setor TI (externa, "
                         "solicitada)")
    with pytest.raises(VagaFechada):
        vaga.receber(Candidatura(joao, DIA))


def test_vaga_sem_descricao(cargo, setor):
    with pytest.raises(CandidaturaInvalida):
        Vaga(1, cargo, setor, "", False, DIA)


def test_receber_e_buscar(vaga, joao, marina):
    a, b = Candidatura(joao, DIA), Candidatura(marina, DIA)
    vaga.receber(a)
    vaga.receber(b)
    assert vaga.candidaturas() == [a, b]
    assert a.vaga is vaga
    assert vaga.candidatura_de(marina.cpf) is b


def test_mesma_pessoa_duas_vezes(vaga, joao):
    vaga.receber(Candidatura(joao, DIA))
    with pytest.raises(CandidaturaDuplicada):
        vaga.receber(Candidatura(joao, DIA))


def test_vaga_interna_recusa_quem_e_de_fora(cargo, setor, joao):
    vaga = Vaga(2, cargo, setor, "x", True, DIA)
    vaga.abrir(DIA)
    with pytest.raises(CandidaturaInvalida, match="interna"):
        vaga.receber(Candidatura(joao, DIA))


def test_preencher_encerra_as_outras(vaga, joao, marina):
    a, b = Candidatura(joao, DIA), Candidatura(marina, DIA)
    vaga.receber(a)
    vaga.receber(b)
    b.avancar(E.REPROVADA, "Perfil diferente", hoje=DIA)
    vaga.preencher(date(2026, 12, 20))
    assert vaga.status is StatusVaga.PREENCHIDA
    assert vaga.encerrada_em == date(2026, 12, 20)
    assert a.etapa is E.ENCERRADA
    # Quem já tinha terminado fica como estava.
    assert b.etapa is E.REPROVADA
    with pytest.raises(VagaFechada):
        vaga.receber(Candidatura(joao, DIA))


def test_cancelar_exige_motivo(vaga):
    with pytest.raises(CandidaturaInvalida):
        vaga.cancelar(" ")
    vaga.cancelar("Orçamento congelado", DIA)
    assert (vaga.status, vaga.motivo) == (StatusVaga.CANCELADA,
                                          "Orçamento congelado")
    with pytest.raises(TransicaoDeStatusInvalida):
        vaga.abrir(DIA)
