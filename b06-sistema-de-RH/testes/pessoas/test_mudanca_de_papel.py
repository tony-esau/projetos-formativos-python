"""Promoções: o objeto muda de classe, mas a pessoa é a mesma."""

from datetime import date
from decimal import Decimal

import pytest

from rh.beneficios.beneficio import BeneficioFixo
from rh.excecoes import PapelInvalido
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import ESTADO_DA_PESSOA
from rh.pessoas.gestor import Gestor

# Os atributos que o __init__ preenche com os dados de sempre, e que
# por isso não precisam estar em ESTADO_DA_PESSOA.
DADOS_DO_CONSTRUTOR = {"nome", "_cpf", "_email", "_telefone", "_matricula",
                       "_data_admissao", "_cargo", "_setor", "_salario",
                       "_ativo", "_data_desligamento"}


def test_nenhum_atributo_esquecido(ana):
    """Se um atributo novo surgir no Funcionario e ninguém lembrar de pô-lo
    em ESTADO_DA_PESSOA, a promoção perderia o dado. Este teste avisa."""

    assert set(vars(ana)) == DADOS_DO_CONSTRUTOR | set(ESTADO_DA_PESSOA)


def test_a_partir_de_cria_a_classe_que_chamou(empresa, ana):
    # O mesmo método herdado: a classe criada é a que fez a chamada.
    gestora = Gestor.a_partir_de(ana)
    assert type(gestora) is Gestor
    analista = AnalistaRH.a_partir_de(gestora, empresa)
    assert type(analista) is AnalistaRH
    assert analista.historico() == ana.historico()


def test_promover_a_analista_rh(empresa, gerente, analista, ana):
    ana.definir_senha("segredo1")
    analista.conceder_beneficio(ana, BeneficioFixo("Plano", Decimal("450")))
    gerente.avaliar(ana, 4, hoje=date(2026, 12, 1))
    eventos = len(ana.historico())

    nova = gerente.promover_a_analista_rh(ana)

    assert isinstance(nova, AnalistaRH)
    assert empresa.buscar_por_matricula(ana.matricula) is nova
    assert nova.confere_senha("segredo1")
    assert [b.nome for b in nova.beneficios()] == ["Plano"]
    assert nova.avaliacao_do_ano(2026).nota == 4
    assert len(nova.historico()) == eventos + 1
    assert nova.historico()[-1].descricao == "Passou a ser analista de RH"
    assert nova in nova.setor.funcionarios()
    assert ana not in nova.setor.funcionarios()
    # E já age como RH.
    nova.registrar_treinamento(analista, "Excel", 8, date(2026, 12, 1))


def test_so_funcionario_comum_vira_analista(empresa, gerente, ana):
    gestora = gerente.promover_a_gestor(ana,
                                        empresa.buscar_setor("Financeiro"))
    with pytest.raises(PapelInvalido):
        gerente.promover_a_analista_rh(gestora)
    with pytest.raises(PapelInvalido):
        gerente.promover_a_analista_rh(gerente)
