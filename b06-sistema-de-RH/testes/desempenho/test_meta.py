from datetime import date

import pytest

from rh.desempenho.meta import Meta, StatusMeta
from rh.excecoes import MetaInvalida, TransicaoDeStatusInvalida

CRIADA = date(2026, 10, 1)
PRAZO = date(2026, 12, 31)


@pytest.fixture
def meta():
    return Meta("  Publicar o relatório ", PRAZO, CRIADA, 4)


def test_meta_nova(meta):
    assert meta.descricao == "Publicar o relatório"
    assert meta.status is StatusMeta.EM_ANDAMENTO
    assert meta.definida_por == 4
    assert str(meta) == ("Publicar o relatório (até 31/12/2026) · "
                         "Em andamento")


@pytest.mark.parametrize("descricao, prazo", [(" ", PRAZO),
                                              ("x", CRIADA),
                                              ("x", date(2026, 9, 1))])
def test_meta_invalida(descricao, prazo):
    with pytest.raises(MetaInvalida):
        Meta(descricao, prazo, CRIADA)


def test_atrasada_so_depois_do_prazo(meta):
    assert not meta.atrasada(PRAZO)
    assert meta.atrasada(date(2027, 1, 1))


@pytest.mark.parametrize("atingida, status", [
    (True, StatusMeta.ATINGIDA), (False, StatusMeta.NAO_ATINGIDA)])
def test_concluir(meta, atingida, status):
    meta.concluir(atingida, date(2027, 1, 5), por=4)
    assert meta.status is status
    assert (meta.concluida_em, meta.concluida_por) == (date(2027, 1, 5), 4)
    # Concluída, deixa de estar atrasada.
    assert not meta.atrasada(date(2027, 2, 1))


def test_concluir_duas_vezes(meta):
    meta.concluir(True, PRAZO)
    with pytest.raises(TransicaoDeStatusInvalida, match="já foi"):
        meta.concluir(False, PRAZO)


def test_concluir_antes_de_criar(meta):
    with pytest.raises(MetaInvalida):
        meta.concluir(True, date(2026, 9, 1))
