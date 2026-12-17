from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import (CargoNaoEncontrado, CpfDuplicado, EmailInvalido,
                         FuncionarioNaoEncontrado, NomeDuplicado,
                         SalarioForaDaFaixa, SetorNaoEncontrado)
from rh.organizacao.cargo import Cargo
from rh.organizacao.setor import Setor
from rh.pessoas.evento_historico import TipoEvento
from rh.pessoas.funcionario import Funcionario

CPF_ANA = "529.982.247-25"
CPF_BRUNO = "987.654.321-00"


def test_analista_e_um_funcionario(analista):
    assert isinstance(analista, Funcionario)
    assert analista.papel() == "Analista de RH"
    assert str(analista) == "Davi Melo (Analista de RH)"


def test_admitir(empresa, ana):
    assert type(ana) is Funcionario
    assert ana.matricula == 3
    assert empresa.buscar_por_matricula(3) is ana
    assert ana in empresa.buscar_setor("Financeiro")


def test_admitir_cpf_repetido_nao_mexe_no_setor(empresa, analista, ana):
    financeiro = empresa.buscar_setor("Financeiro")
    with pytest.raises(CpfDuplicado):
        analista.admitir("Outra Ana", CPF_ANA,
                         empresa.buscar_cargo("Analista"), financeiro,
                         Decimal("4000"))
    assert len(financeiro) == 1


def test_admitir_em_setor_de_fora(empresa, analista):
    with pytest.raises(SetorNaoEncontrado):
        analista.admitir("Bruno", CPF_BRUNO,
                         empresa.buscar_cargo("Analista"),
                         Setor("Financeiro"), Decimal("4000"))


def test_admitir_com_cargo_de_fora(empresa, analista):
    cargo = Cargo("Analista", Decimal("3000"), Decimal("5000"))
    with pytest.raises(CargoNaoEncontrado):
        analista.admitir("Bruno", CPF_BRUNO, cargo,
                         empresa.buscar_setor("TI"), Decimal("4000"))


def test_admitir_com_dado_invalido_nao_cadastra(empresa, analista):
    ti = empresa.buscar_setor("TI")
    with pytest.raises(EmailInvalido):
        analista.admitir("Bruno", CPF_BRUNO,
                         empresa.buscar_cargo("Analista"), ti,
                         Decimal("4000"), email="sem-arroba")
    with pytest.raises(SalarioForaDaFaixa):
        analista.admitir("Bruno", CPF_BRUNO,
                         empresa.buscar_cargo("Analista"), ti,
                         Decimal("9999"))
    assert len(ti) == 0
    assert len(empresa) == 2


def test_desligar(empresa, analista, ana):
    analista.desligar(ana, date(2026, 6, 30))
    assert not ana.ativo
    assert ana not in empresa.funcionarios_ativos()
    assert ana in empresa.funcionarios()


def test_nao_mexe_em_funcionario_de_fora(empresa, analista):
    de_fora = Funcionario("Bruno", CPF_BRUNO, 50,
                          empresa.buscar_cargo("Analista"),
                          Setor("Outro"), Decimal("4000"))
    with pytest.raises(FuncionarioNaoEncontrado):
        analista.desligar(de_fora)
    with pytest.raises(FuncionarioNaoEncontrado):
        analista.reajustar_salario(de_fora, Decimal("4500"))


def test_alterar_cargo(empresa, analista, ana):
    coordenador = empresa.buscar_cargo("Coordenador")
    analista.alterar_cargo(ana, coordenador, Decimal("6500"))
    assert ana.cargo is coordenador
    assert ana.salario == Decimal("6500")


def test_transferir(empresa, analista, ana):
    ti = empresa.buscar_setor("TI")
    analista.transferir(ana, ti)
    assert ana.setor is ti
    assert ana not in empresa.buscar_setor("Financeiro")


def test_reajustar_salario(analista, ana):
    analista.reajustar_salario(ana, Decimal("4800"))
    assert ana.salario == Decimal("4800")


def test_cadastrar_setor_e_cargo(empresa, analista):
    compras = analista.cadastrar_setor("Compras")
    caixa = analista.cadastrar_cargo("Caixa", Decimal("1600"),
                                     Decimal("2200"))
    assert empresa.buscar_setor("compras") is compras
    assert empresa.buscar_cargo("CAIXA") is caixa
    with pytest.raises(NomeDuplicado):
        analista.cadastrar_setor("TI")


def test_consultar_historico(analista, ana):
    analista.reajustar_salario(ana, Decimal("4800"))
    tipos = [e.tipo for e in analista.consultar_historico(ana)]
    assert tipos == [TipoEvento.ADMISSAO, TipoEvento.REAJUSTE]


def test_redefinir_senha(analista, ana):
    ana.definir_senha("segredo1")
    analista.redefinir_senha(ana)
    assert not ana.tem_senha
