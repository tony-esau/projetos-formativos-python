"""O vínculo ligado às pessoas."""

from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import FuncionarioDesligado
from rh.folha.vinculo import VinculoCLT, VinculoEstagio, VinculoPJ
from rh.pessoas.evento_historico import TipoEvento


def test_admissao_e_clt_por_padrao(ana):
    assert ana.vinculo == VinculoCLT()
    assert "Vínculo: CLT" in ana.resumo()


def test_admitir_com_outro_vinculo(empresa, analista):
    igor = analista.admitir("Igor Matos", "987.654.321-00",
                            empresa.buscar_cargo("Analista"),
                            empresa.buscar_setor("TI"), Decimal("3000"),
                            vinculo=VinculoEstagio())
    assert igor.vinculo == VinculoEstagio()


def test_alterar_vinculo_fica_no_historico(analista, ana):
    analista.alterar_vinculo(ana, VinculoPJ())
    assert ana.vinculo == VinculoPJ()
    evento = ana.historico()[-1]
    assert evento.tipo is TipoEvento.VINCULO
    assert evento.descricao == "Vínculo de CLT para PJ"
    assert evento.registrado_por == analista.matricula


def test_mesmo_vinculo_nao_registra(analista, ana):
    total = len(ana.historico())
    analista.alterar_vinculo(ana, VinculoCLT())
    assert len(ana.historico()) == total


def test_vinculo_so_de_leitura(ana):
    with pytest.raises(AttributeError):
        ana.vinculo = VinculoPJ()


def test_desligado_nao_muda_de_vinculo(analista, ana):
    analista.desligar(ana, date(2026, 6, 30))
    with pytest.raises(FuncionarioDesligado):
        analista.alterar_vinculo(ana, VinculoPJ())


def test_promocao_mantem_o_vinculo(empresa, gerente, analista, ana):
    analista.alterar_vinculo(ana, VinculoPJ())
    gestora = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    assert gestora.vinculo == VinculoPJ()
