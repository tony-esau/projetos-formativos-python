from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import (CpfInvalido, FuncionarioDesligado,
                         SalarioForaDaFaixa, SenhaIncorreta, SenhaInvalida)
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.pessoa import Pessoa


@pytest.fixture
def analista():
    return Cargo("Analista de dados", Decimal("3000"), Decimal("5000"))


@pytest.fixture
def gerente():
    return Cargo("Gerente", Decimal("7000"), Decimal("12000"))


@pytest.fixture
def financeiro():
    return Setor("Financeiro")


@pytest.fixture
def ti():
    return Setor("TI")


@pytest.fixture
def ana(analista, financeiro):
    return Funcionario("Ana Souza", "529.982.247-25", 1, analista,
                       financeiro, Decimal("4000"), date(2024, 3, 10),
                       email="ana@empresa.com")


def test_funcionario_e_uma_pessoa(ana):
    assert isinstance(ana, Pessoa)
    assert ana.papel() == "Funcionário"
    assert str(ana) == "Ana Souza (Funcionário)"


def test_super_init_valida_o_cpf(analista, financeiro):
    with pytest.raises(CpfInvalido):
        Funcionario("Ana", "111.111.111-11", 1, analista, financeiro,
                    Decimal("4000"))


def test_admissao(ana, financeiro):
    assert ana.matricula == 1
    assert ana.ativo
    assert ana.data_desligamento is None
    assert ana in financeiro
    [evento] = ana.historico()
    assert evento.tipo is TipoEvento.ADMISSAO
    assert evento.data == date(2024, 3, 10)


def test_salario_fora_da_faixa_impede_a_admissao(analista, financeiro):
    with pytest.raises(SalarioForaDaFaixa):
        Funcionario("Ana", "529.982.247-25", 1, analista, financeiro,
                    Decimal("9000"))
    assert len(financeiro) == 0


@pytest.mark.parametrize("atributo", ["matricula", "cargo", "setor",
                                      "ativo", "data_admissao"])
def test_atributos_so_de_leitura(ana, atributo):
    with pytest.raises(AttributeError):
        setattr(ana, atributo, None)


def test_reajuste_valido_fica_no_historico(ana):
    ana.salario = Decimal("4500")
    assert ana.salario == Decimal("4500")
    assert ana.historico()[-1].tipo is TipoEvento.REAJUSTE


def test_reajuste_fora_da_faixa(ana):
    with pytest.raises(SalarioForaDaFaixa):
        ana.salario = Decimal("6000")
    assert ana.salario == Decimal("4000")
    assert len(ana.historico()) == 1


def test_historico_devolve_uma_copia(ana):
    ana.historico().clear()
    assert len(ana.historico()) == 1


def test_mudar_cargo_com_novo_salario(ana, gerente):
    ana._mudar_cargo(gerente, Decimal("8000"))
    assert ana.cargo is gerente
    assert ana.salario == Decimal("8000")
    assert ana.historico()[-1].tipo is TipoEvento.MUDANCA_DE_CARGO


def test_mudar_cargo_sem_salario_que_caiba(ana, gerente):
    with pytest.raises(SalarioForaDaFaixa):
        ana._mudar_cargo(gerente)
    assert ana.cargo.nome == "Analista de dados"


def test_mudar_setor_atualiza_os_dois_lados(ana, financeiro, ti):
    ana._mudar_setor(ti)
    assert ana.setor is ti
    assert ana in ti
    assert ana not in financeiro


def test_desligar(ana, financeiro):
    ana._desligar(date(2026, 6, 30))
    assert not ana.ativo
    assert ana.data_desligamento == date(2026, 6, 30)
    assert ana not in financeiro
    assert ana.historico()[-1].tipo is TipoEvento.DESLIGAMENTO


def test_nada_muda_depois_de_desligado(ana, ti):
    ana._desligar(date(2026, 6, 30))
    with pytest.raises(FuncionarioDesligado):
        ana.salario = Decimal("4500")
    with pytest.raises(FuncionarioDesligado):
        ana._mudar_setor(ti)
    with pytest.raises(FuncionarioDesligado):
        ana._desligar()


@pytest.mark.parametrize("hoje, anos", [
    (date(2025, 3, 9), 0), (date(2025, 3, 10), 1), (date(2026, 12, 16), 2),
])
def test_tempo_de_casa(ana, hoje, anos):
    assert ana.tempo_de_casa(hoje) == anos


def test_tempo_de_casa_para_no_desligamento(ana):
    ana._desligar(date(2025, 3, 10))
    assert ana.tempo_de_casa(date(2030, 1, 1)) == 1


def test_resumo(ana):
    texto = ana.resumo()
    assert "Ana Souza · matrícula 1 · ativo" in texto
    assert "CPF: 529.982.247-25" in texto
    assert "Salário: R$ 4.000,00" in texto


# ---------------- senha ----------------
def test_comeca_sem_senha(ana):
    assert not ana.tem_senha
    assert not ana.confere_senha("qualquer")


def test_criar_e_trocar_senha(ana):
    ana.definir_senha("segredo1")
    assert ana.confere_senha("segredo1")
    with pytest.raises(SenhaIncorreta):
        ana.definir_senha("outra123", atual="errada")
    ana.definir_senha("outra123", atual="segredo1")
    assert ana.confere_senha("outra123")


def test_senha_curta(ana):
    with pytest.raises(SenhaInvalida):
        ana.definir_senha("123")
    assert not ana.tem_senha


def test_apagar_senha(ana):
    ana.definir_senha("segredo1")
    ana._apagar_senha()
    assert not ana.tem_senha
