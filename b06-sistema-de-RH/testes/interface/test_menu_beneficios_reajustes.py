"""Telas de benefícios e de reajustes."""

from decimal import Decimal

import pytest

from interface import menu_beneficios, menu_rh
from interface.exemplo import empresa_de_exemplo
from rh.excecoes import BeneficioInvalido
from rh.folha.vinculo import VinculoCLT
from rh.solicitacao import StatusSolicitacao


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


@pytest.fixture
def davi(empresa):
    return empresa.buscar_por_matricula(2)


@pytest.fixture
def carla(empresa):
    return empresa.buscar_por_matricula(1)


# ---------------- benefícios ----------------
def test_conceder_vale_transporte(digitar, empresa, davi):
    elias = empresa.buscar_por_matricula(5)
    davi.alterar_vinculo(elias, VinculoCLT())
    digitar("5", "1", "10,50", "22")
    menu_rh.conceder_beneficio(empresa, davi)
    [vt] = elias.beneficios()
    assert vt.custo_mensal() == Decimal("231.00")


def test_conceder_beneficio_fixo_sem_desconto(digitar, empresa, davi):
    bruno = empresa.buscar_por_matricula(3)
    digitar("3", "2", "Vale-refeição", "600", "")
    menu_rh.conceder_beneficio(empresa, davi)
    vr = bruno.beneficios()[-1]
    assert (vr.nome, vr.desconto_funcionario(bruno.salario)) == \
        ("Vale-refeição", Decimal("0"))


def test_vale_transporte_para_pj_e_recusado(digitar, empresa, davi):
    digitar("5", "1", "10", "22")
    with pytest.raises(BeneficioInvalido):
        menu_rh.conceder_beneficio(empresa, davi)


def test_retirar_beneficio(digitar, empresa, davi):
    digitar("3", "1")
    menu_rh.retirar_beneficio(empresa, davi)
    assert empresa.buscar_por_matricula(3).beneficios() == []


def test_mostrar_beneficios(empresa, capsys):
    menu_beneficios.mostrar_beneficios(empresa.buscar_por_matricula(3))
    saida = capsys.readouterr().out
    # Bruno: VT de R$ 264,00; 6% de 4.100 = 246, a empresa paga 18.
    # Na tabela, o "R$" sai dos valores e vira uma nota embaixo.
    assert "246,00" in saida and "18,00" in saida
    assert "Valores em reais (R$)" in saida


def test_resumo_na_ficha(empresa):
    assert menu_beneficios.resumo_beneficios(
        empresa.buscar_por_matricula(5)) == "Benefícios: nenhum"
    assert menu_beneficios.resumo_beneficios(
        empresa.buscar_por_matricula(8)) == "Benefícios: Plano de saúde"


# ---------------- reajustes ----------------
def test_pedir_reajuste_sem_mudar_cargo(digitar, empresa, davi):
    digitar("6", "n", "4000", "2800", "Meta batida")
    menu_rh.solicitar_reajuste(empresa, davi)
    pedido = empresa.reajustes_pendentes()[-1]
    assert (pedido.nome, pedido.novo_salario) == ("Fernanda Alves",
                                                  Decimal("2800"))
    # O salário só muda quando a gerente aprova.
    assert empresa.buscar_por_matricula(6).salario == Decimal("2600")


def test_pedir_promocao(digitar, empresa, davi):
    digitar("3", "s", "3", "6500", "Vai coordenar a equipe")
    menu_rh.solicitar_reajuste(empresa, davi)
    pedido = empresa.reajustes_pendentes()[-1]
    assert pedido.novo_cargo.nome == "Coordenador"


def test_gerente_aprova(digitar, empresa, carla):
    digitar("1", "s")
    menu_rh.decidir_reajustes(empresa, carla)
    assert empresa.buscar_por_matricula(8).salario == Decimal("5000")


def test_gerente_recusa(digitar, empresa, carla):
    digitar("1", "n", "Fora do orçamento")
    menu_rh.decidir_reajustes(empresa, carla)
    [pedido] = empresa.reajustes()
    assert pedido.status is StatusSolicitacao.RECUSADA
    assert empresa.buscar_por_matricula(8).salario == Decimal("4500")


def test_sem_pedidos(empresa, carla, capsys):
    empresa.reajustes_pendentes()[0].cancelar()
    menu_rh.decidir_reajustes(empresa, carla)
    assert "Não há nada" in capsys.readouterr().out


def test_reajuste_coletivo(digitar, empresa, carla, capsys):
    digitar("5", "Dissídio 2027", "s")
    menu_rh.reajuste_coletivo(empresa, carla)
    # Só os 6 ativos CLT: o Elias é PJ e o Gustavo foi desligado.
    assert empresa.buscar_por_matricula(6).salario == Decimal("2730.00")
    assert empresa.buscar_por_matricula(5).salario == Decimal("5200")
    assert empresa.buscar_por_matricula(7).salario == Decimal("2450")
    assert "6 funcionário(s)" in capsys.readouterr().out


def test_reajuste_coletivo_desistido(digitar, empresa, carla):
    digitar("5", "Dissídio 2027", "n")
    menu_rh.reajuste_coletivo(empresa, carla)
    assert empresa.buscar_por_matricula(6).salario == Decimal("2600")
