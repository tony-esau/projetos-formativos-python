"""Pedidos de reajuste e reajuste coletivo."""

from datetime import date
from decimal import Decimal as D

import pytest

from rh.excecoes import (FuncionarioDesligado, PapelInvalido,
                         ReajusteInvalido, SalarioForaDaFaixa,
                         TransicaoDeStatusInvalida)
from rh.folha.vinculo import VinculoPJ
from rh.pessoas.evento_historico import TipoEvento
from rh.solicitacao import StatusSolicitacao


@pytest.fixture
def pedido(analista, ana):
    """Um pedido do Davi: a Ana de R$ 4.000 para R$ 4.400."""

    return analista.solicitar_reajuste(ana, D("4400"), "Bom desempenho")


# ---------------- pedir ----------------
def test_pedido_fica_pendente(empresa, analista, pedido):
    assert pedido.status is StatusSolicitacao.PENDENTE
    assert pedido.solicitado_por == analista.matricula
    assert empresa.reajustes_pendentes() == [pedido]
    assert str(pedido) == ("Ana Souza: R$ 4.000,00 → R$ 4.400,00 (+10,0%) "
                           "· Pendente")
    assert empresa.registro()[-1].tipo is TipoEvento.REAJUSTE_SOLICITADO


def test_pedido_nao_muda_o_salario_ainda(pedido, ana):
    assert ana.salario == D("4000")


@pytest.mark.parametrize("salario, justificativa, trecho", [
    ("4400", "  ", "justificativa"),
    ("4000", "x", "não muda nada"),
    ("5500", "x", "fora da faixa"),
])
def test_pedidos_recusados_na_hora(analista, ana, salario, justificativa,
                                   trecho):
    with pytest.raises((ReajusteInvalido, SalarioForaDaFaixa),
                       match=trecho):
        analista.solicitar_reajuste(ana, D(salario), justificativa)


def test_um_pedido_pendente_por_pessoa(analista, ana, pedido):
    with pytest.raises(ReajusteInvalido, match="Já existe"):
        analista.solicitar_reajuste(ana, D("4500"), "outro")


def test_desligado_nao_recebe_pedido(analista, ana):
    analista.desligar(ana, date(2026, 6, 30))
    with pytest.raises(FuncionarioDesligado):
        analista.solicitar_reajuste(ana, D("4400"), "x")


# ---------------- decidir ----------------
def test_aprovar_aplica_o_salario(empresa, gerente, ana, pedido):
    gerente.aprovar_reajuste(pedido)
    assert ana.salario == D("4400")
    assert pedido.status is StatusSolicitacao.APROVADA
    evento = ana.historico()[-1]
    assert (evento.tipo, evento.registrado_por) == (TipoEvento.REAJUSTE,
                                                    gerente.matricula)
    assert empresa.reajustes_pendentes() == []


def test_promocao_de_cargo_pelo_pedido(empresa, gerente, analista, ana):
    coordenador = empresa.buscar_cargo("Coordenador")
    pedido = analista.solicitar_reajuste(ana, D("6500"), "Promoção",
                                         coordenador)
    assert "como Coordenador" in str(pedido)
    gerente.aprovar_reajuste(pedido)
    assert (ana.cargo, ana.salario) == (coordenador, D("6500"))
    assert ana.historico()[-1].tipo is TipoEvento.MUDANCA_DE_CARGO


def test_recusar(gerente, ana, pedido):
    gerente.recusar_reajuste(pedido, "Sem orçamento")
    assert pedido.motivo_recusa == "Sem orçamento"
    assert ana.salario == D("4000")
    with pytest.raises(TransicaoDeStatusInvalida):
        gerente.aprovar_reajuste(pedido)


def test_quem_pediu_nao_decide(gerente, ana):
    pedido = gerente.solicitar_reajuste(ana, D("4400"), "x")
    with pytest.raises(PapelInvalido, match="Quem pediu"):
        gerente.aprovar_reajuste(pedido)


def test_faixa_mudou_antes_da_aprovacao(empresa, gerente, ana, pedido):
    gerente.definir_faixa_salarial(empresa.buscar_cargo("Analista"),
                                   D("3000"), D("4200"))
    with pytest.raises(SalarioForaDaFaixa):
        gerente.aprovar_reajuste(pedido)
    assert pedido.status is StatusSolicitacao.PENDENTE
    assert ana.salario == D("4000")


def test_aprovacao_depois_de_uma_promocao(empresa, gerente, ana, pedido):
    # O objeto da Ana muda na promoção; o pedido acha a pessoa pela
    # matrícula.
    gestora = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    gerente.aprovar_reajuste(pedido)
    assert gestora.salario == D("4400")


# ---------------- reajuste coletivo ----------------
def test_reajuste_coletivo_so_para_clt(empresa, gerente, analista, ana):
    salarios = {f.matricula: f.salario
                for f in empresa.funcionarios_ativos()}
    total = gerente.aplicar_reajuste_coletivo(D("5"), "Dissídio")
    assert total == 3
    assert ana.salario == D("4200.00")
    assert gerente.salario == salarios[gerente.matricula] * D("1.05")
    assert "Reajuste coletivo de 5%" in empresa.registro()[-1].descricao


def test_pj_fica_de_fora_do_coletivo(empresa, gerente, analista, ana):
    analista.alterar_vinculo(ana, VinculoPJ())
    assert gerente.aplicar_reajuste_coletivo(D("5"), "Dissídio") == 2
    assert ana.salario == D("4000")


def test_coletivo_tudo_ou_nada(gerente, analista, ana):
    # 30% leva a Ana para R$ 5.200, acima do máximo de R$ 5.000.
    with pytest.raises(SalarioForaDaFaixa, match="Ana Souza"):
        gerente.aplicar_reajuste_coletivo(D("30"), "x")
    assert ana.salario == D("4000")
    assert analista.salario == D("4000")


@pytest.mark.parametrize("percentual, justificativa", [("0", "x"),
                                                        ("5", " ")])
def test_coletivo_invalido(gerente, percentual, justificativa):
    with pytest.raises(ReajusteInvalido):
        gerente.aplicar_reajuste_coletivo(D(percentual), justificativa)
