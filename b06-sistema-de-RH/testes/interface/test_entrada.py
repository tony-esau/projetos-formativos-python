from datetime import date
from decimal import Decimal

import pytest

from interface import entrada
from rh.folha.competencia import Competencia
from rh.validacao import validar_cpf


def test_ler_texto_repete_ate_ter_resposta(digitar, capsys):
    digitar("", "   ", " Ana ")
    assert entrada.ler_texto("Nome") == "Ana"
    assert capsys.readouterr().out.count("obrigatório") == 2


def test_ler_texto_opcional(digitar):
    digitar("")
    assert entrada.ler_texto("Apelido", obrigatorio=False) is None


def test_ler_validado_usa_a_funcao_recebida(digitar, capsys):
    digitar("123", "529.982.247-25")
    assert entrada.ler_validado("CPF", validar_cpf) == "52998224725"
    assert "não está no formato" in capsys.readouterr().out


def test_ler_inteiro_com_limites(digitar):
    digitar("abc", "9", "-1", "3")
    assert entrada.ler_inteiro("Opção", 0, 5) == 3


@pytest.mark.parametrize("texto, valor", [
    ("4500", "4500"), ("4500,50", "4500.50"), ("4.500,50", "4500.50"),
    ("4500.50", "4500.50"), ("R$ 1.234,00", "1234.00"),
])
def test_texto_para_decimal(texto, valor):
    assert entrada.texto_para_decimal(texto) == Decimal(valor)


def test_texto_para_decimal_invalido():
    with pytest.raises(ValueError):
        entrada.texto_para_decimal("quatro mil")


def test_ler_decimal_recusa_zero_e_texto(digitar):
    digitar("mil", "0", "1500,00")
    assert entrada.ler_decimal("Salário") == Decimal("1500.00")


def test_ler_data(digitar):
    digitar("31/02/2026", "2026-12-01", "01/12/2026")
    assert entrada.ler_data("Data") == date(2026, 12, 1)


def test_ler_data_vazia_e_hoje(digitar):
    digitar("")
    assert entrada.ler_data("Data") == date.today()


def test_confirmar(digitar):
    digitar("talvez", "S")
    assert entrada.confirmar("Continuar?")
    digitar("não")
    assert not entrada.confirmar("Continuar?")


def test_escolher_item(digitar):
    digitar("2")
    assert entrada.escolher_item("Cores", ["azul", "verde"]) == "verde"


def test_escolher_item_cancelado_ou_vazio(digitar):
    digitar("0")
    assert entrada.escolher_item("Cores", ["azul"]) is None
    assert entrada.escolher_item("Cores", []) is None


def test_ler_competencia(digitar):
    digitar("13/2026", "03/2026")
    assert entrada.ler_competencia("Mês") == Competencia(2026, 3)
    digitar("")
    assert entrada.ler_competencia("Mês") == Competencia.de_data(
        date.today())
