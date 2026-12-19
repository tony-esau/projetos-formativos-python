"""Avaliações, metas e treinamentos ligados às pessoas."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from rh.desempenho.meta import StatusMeta
from rh.excecoes import (AvaliacaoInvalida, FuncionarioDesligado,
                         MetaInvalida, PapelInvalido, TreinamentoInvalido)
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.gestor import Gestor
from rh.pessoas.lider import Lider

DIA = date(2026, 12, 10)


@pytest.fixture
def gestora(empresa, gerente, ana):
    """A Ana, promovida a gestora do Financeiro."""

    return gerente.promover_a_gestor(ana, empresa.buscar_setor("Financeiro"))


@pytest.fixture
def bia(empresa, analista, gestora):
    """Alguém da equipe da Ana, com mais de 90 dias de casa."""

    return analista.admitir("Bia Lima", "123.456.789-09",
                            empresa.buscar_cargo("Analista"),
                            empresa.buscar_setor("Financeiro"),
                            Decimal("3500"), date(2025, 1, 6))


def test_gestor_e_gerente_sao_lideres(gestora, gerente):
    assert isinstance(gestora, Lider) and isinstance(gerente, Lider)
    # A ordem em que o Python procura os métodos (MRO).
    assert Gestor.__mro__.index(Lider) > Gestor.__mro__.index(Gestor)


# ---------------- avaliar ----------------
def test_gestora_avalia_a_equipe(gestora, bia):
    avaliacao = gestora.avaliar(bia, 4, hoje=DIA)
    assert bia.avaliacoes() == [avaliacao]
    assert bia.avaliacao_do_ano(2026) is avaliacao
    assert avaliacao.avaliador == gestora.matricula
    evento = bia.historico()[-1]
    assert evento.tipo is TipoEvento.AVALIACAO
    assert evento.descricao == "Avaliação de 2026: nota 4 (acima do " \
                               "esperado)"


def test_uma_avaliacao_por_ano(gestora, bia):
    gestora.avaliar(bia, 3, hoje=DIA)
    with pytest.raises(AvaliacaoInvalida, match="já foi"):
        gestora.avaliar(bia, 4, hoje=DIA + timedelta(days=5))
    # No ano seguinte, pode de novo.
    gestora.avaliar(bia, 4, hoje=date(2027, 12, 1))
    assert [a.ano for a in bia.avaliacoes()] == [2026, 2027]


def test_periodo_de_experiencia(empresa, analista, gestora):
    nova = analista.admitir("Caio Reis", "987.654.321-00",
                            empresa.buscar_cargo("Analista"),
                            empresa.buscar_setor("Financeiro"),
                            Decimal("3500"), DIA - timedelta(days=89))
    with pytest.raises(AvaliacaoInvalida, match="experiência"):
        gestora.avaliar(nova, 3, hoje=DIA)
    gestora.avaliar(nova, 3, hoje=DIA + timedelta(days=1))


def test_gestora_nao_avalia_fora_da_equipe(gestora, analista):
    with pytest.raises(PapelInvalido, match="não é da equipe"):
        gestora.avaliar(analista, 3, hoje=DIA)


def test_gerente_avalia_a_gestora_e_quem_nao_tem_gestor(gerente, analista,
                                                        gestora, bia):
    # O RH não tem gestor: o Davi é avaliado pela Carla.
    assert {f.nome for f in gerente.liderados()} == {"Davi Melo",
                                                     "Ana Souza"}
    gerente.avaliar(gestora, 5, "Montou a equipe", DIA)
    with pytest.raises(PapelInvalido, match="gestor do setor, Ana"):
        gerente.avaliar(bia, 3, hoje=DIA)
    with pytest.raises(PapelInvalido, match="próprio desempenho"):
        gerente.avaliar(gerente, 3, hoje=DIA)


def test_sem_avaliacao(gestora, bia):
    assert gestora.sem_avaliacao(2026) == [bia]
    gestora.avaliar(bia, 3, hoje=DIA)
    assert gestora.sem_avaliacao(2026) == []


def test_promocao_mantem_o_desempenho(empresa, gerente, analista, ana):
    gerente.avaliar(ana, 4, hoje=DIA)
    analista.registrar_treinamento(ana, "Excel", 10, date(2026, 5, 1))
    gestora = gerente.promover_a_gestor(ana,
                                        empresa.buscar_setor("Financeiro"))
    assert gestora.avaliacao_do_ano(2026).nota == 4
    assert gestora.horas_de_treinamento() == 10


# ---------------- metas ----------------
def test_metas(gestora, bia):
    meta = gestora.definir_meta(bia, "Fechar o caixa", date(2027, 1, 31),
                                DIA)
    assert bia.metas_em_andamento() == [meta]
    assert gestora.metas_dos_liderados() == [(bia, meta)]
    gestora.concluir_meta(bia, meta, False, date(2027, 2, 2))
    assert meta.status is StatusMeta.NAO_ATINGIDA
    assert bia.metas_em_andamento() == []
    assert "Meta concluída" in bia.historico()[-1].descricao


def test_metas_ordenadas_pelo_prazo(gestora, bia):
    tarde = gestora.definir_meta(bia, "B", date(2027, 6, 1), DIA)
    cedo = gestora.definir_meta(bia, "A", date(2027, 1, 1), DIA)
    assert bia.metas() == [cedo, tarde]


def test_concluir_meta_de_outra_pessoa(gestora, bia, empresa, analista):
    caio = analista.admitir("Caio Reis", "987.654.321-00",
                            empresa.buscar_cargo("Analista"),
                            empresa.buscar_setor("Financeiro"),
                            Decimal("3500"), date(2024, 1, 8))
    meta = gestora.definir_meta(bia, "Fechar o caixa", date(2027, 1, 31),
                                DIA)
    with pytest.raises(MetaInvalida, match="não é de Caio"):
        gestora.concluir_meta(caio, meta, True, DIA)


def test_desligado_nao_recebe_meta(gestora, bia, analista):
    analista.desligar(bia, DIA)
    with pytest.raises((FuncionarioDesligado, PapelInvalido)):
        gestora.definir_meta(bia, "x", date(2027, 1, 1), DIA)


# ---------------- treinamentos ----------------
def test_treinamentos_e_horas(analista, bia):
    analista.registrar_treinamento(bia, "Excel", 20, date(2025, 11, 3))
    analista.registrar_treinamento(bia, "Power BI", 16, date(2026, 3, 9))
    assert bia.horas_de_treinamento() == 36
    assert bia.horas_de_treinamento(2026) == 16
    assert [t.nome for t in bia.treinamentos()] == ["Excel", "Power BI"]
    assert bia.historico()[-1].tipo is TipoEvento.TREINAMENTO


@pytest.mark.parametrize("dia, trecho", [
    (date.today() + timedelta(days=1), "depois de concluído"),
    (date(2024, 12, 31), "antes da admissão"),
])
def test_treinamento_em_data_errada(analista, bia, dia, trecho):
    with pytest.raises(TreinamentoInvalido, match=trecho):
        analista.registrar_treinamento(bia, "Excel", 20, dia)
