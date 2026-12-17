from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import (CargoNaoEncontrado, CpfDuplicado, CpfInvalido,
                         FuncionarioNaoEncontrado, MatriculaDuplicada,
                         NomeDuplicado, SetorNaoEncontrado)
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.funcionario import Funcionario

CPF_ANA = "529.982.247-25"
CPF_BRUNO = "111.444.777-35"


@pytest.fixture
def empresa():
    empresa = Empresa("  Padaria Bom Pão ")
    empresa.adicionar_setor(Setor("Financeiro"))
    empresa.adicionar_setor(Setor("TI"))
    empresa.adicionar_cargo(
        Cargo("Analista", Decimal("3000"), Decimal("5000")))
    return empresa


def novo(empresa, nome, cpf, matricula=None, setor="Financeiro"):
    """Cria um funcionário com o setor e o cargo da empresa."""

    return Funcionario(nome, cpf,
                       matricula or empresa.proxima_matricula(),
                       empresa.buscar_cargo("Analista"),
                       empresa.buscar_setor(setor), Decimal("4000"),
                       date(2024, 3, 10))


@pytest.fixture
def ana(empresa):
    ana = novo(empresa, "Ana Souza", CPF_ANA)
    empresa.adicionar_funcionario(ana)
    return ana


def test_empresa_comeca_vazia():
    empresa = Empresa("Padaria")
    assert len(empresa) == 0
    assert empresa.funcionarios() == []
    assert empresa.proxima_matricula() == 1


def test_str_e_repr(empresa, ana):
    assert str(empresa) == "Padaria Bom Pão (1 funcionário(s) ativo(s))"
    assert repr(empresa) == "Empresa(nome='Padaria Bom Pão')"


# ---------------- setores e cargos ----------------
def test_busca_de_setor_ignora_maiusculas_e_espacos(empresa):
    assert empresa.buscar_setor("  financeiro ").nome == "Financeiro"


def test_setor_com_nome_repetido(empresa):
    with pytest.raises(NomeDuplicado):
        empresa.adicionar_setor(Setor("ti"))


def test_setor_inexistente(empresa):
    with pytest.raises(SetorNaoEncontrado):
        empresa.buscar_setor("Marketing")


def test_setores_em_ordem_de_nome(empresa):
    empresa.adicionar_setor(Setor("Compras"))
    nomes = [s.nome for s in empresa.setores()]
    assert nomes == ["Compras", "Financeiro", "TI"]


def test_cargo_com_nome_repetido(empresa):
    with pytest.raises(NomeDuplicado):
        empresa.adicionar_cargo(
            Cargo("ANALISTA", Decimal("1000"), Decimal("2000")))


def test_cargo_inexistente(empresa):
    with pytest.raises(CargoNaoEncontrado):
        empresa.buscar_cargo("Diretor")


# ---------------- funcionários ----------------
def test_adicionar_e_buscar_por_matricula(empresa, ana):
    assert empresa.buscar_por_matricula(1) is ana
    assert empresa.proxima_matricula() == 2


def test_matricula_inexistente(empresa):
    with pytest.raises(FuncionarioNaoEncontrado):
        empresa.buscar_por_matricula(99)


def test_buscar_por_cpf_com_ou_sem_pontuacao(empresa, ana):
    assert empresa.buscar_por_cpf(CPF_ANA) is ana
    assert empresa.buscar_por_cpf("52998224725") is ana


def test_buscar_por_cpf_invalido_ou_inexistente(empresa, ana):
    with pytest.raises(CpfInvalido):
        empresa.buscar_por_cpf("123")
    with pytest.raises(FuncionarioNaoEncontrado):
        empresa.buscar_por_cpf(CPF_BRUNO)


def test_matricula_repetida(empresa, ana):
    bruno = novo(empresa, "Bruno", CPF_BRUNO, matricula=1)
    with pytest.raises(MatriculaDuplicada):
        empresa.adicionar_funcionario(bruno)


def test_cpf_repetido_entre_ativos(empresa, ana):
    assert empresa.cpf_em_uso(CPF_ANA)
    copia = novo(empresa, "Ana de novo", CPF_ANA)
    with pytest.raises(CpfDuplicado):
        empresa.adicionar_funcionario(copia)


def test_readmissao_de_desligado(empresa, ana):
    ana._desligar(date(2025, 1, 31))
    assert not empresa.cpf_em_uso(CPF_ANA)
    de_volta = novo(empresa, "Ana Souza", CPF_ANA)
    empresa.adicionar_funcionario(de_volta)
    assert empresa.buscar_por_cpf(CPF_ANA) is de_volta
    assert len(empresa.funcionarios()) == 2
    assert empresa.funcionarios_ativos() == [de_volta]


def test_setor_de_fora_da_empresa(empresa):
    de_fora = Funcionario("Bruno", CPF_BRUNO, 1,
                          empresa.buscar_cargo("Analista"),
                          Setor("Financeiro"), Decimal("4000"))
    with pytest.raises(SetorNaoEncontrado):
        empresa.adicionar_funcionario(de_fora)


def test_cargo_de_fora_da_empresa(empresa):
    de_fora = Funcionario("Bruno", CPF_BRUNO, 1,
                          Cargo("Analista", Decimal("3000"),
                                Decimal("5000")),
                          empresa.buscar_setor("TI"), Decimal("4000"))
    with pytest.raises(CargoNaoEncontrado):
        empresa.adicionar_funcionario(de_fora)


def test_listas_sao_copias(empresa, ana):
    empresa.funcionarios().clear()
    empresa.setores().clear()
    assert len(empresa.funcionarios()) == 1
    assert len(empresa.setores()) == 2


# ---------------- _substituir ----------------
def test_substituir_na_mesma_matricula(empresa, ana):
    outro = novo(empresa, "Ana Souza", CPF_ANA, matricula=1)
    empresa._substituir(ana, outro)
    assert empresa.buscar_por_matricula(1) is outro


def test_substituir_quem_nao_esta_cadastrado(empresa, ana):
    estranho = novo(empresa, "Bruno", CPF_BRUNO)
    with pytest.raises(FuncionarioNaoEncontrado):
        empresa._substituir(estranho, ana)


def test_substituir_com_outra_matricula(empresa, ana):
    outro = novo(empresa, "Ana Souza", CPF_ANA, matricula=7)
    with pytest.raises(ValueError):
        empresa._substituir(ana, outro)


def test_conferir_funcionario(empresa, ana):
    empresa.conferir_funcionario(ana)
    copia = novo(empresa, "Ana Souza", CPF_ANA, matricula=1)
    with pytest.raises(FuncionarioNaoEncontrado):
        empresa.conferir_funcionario(copia)
