"""O recrutamento pelas mãos do gestor, do RH e do funcionário."""

from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import (CandidatoNaoAprovado, CandidaturaDuplicada,
                         CandidaturaInvalida, CpfDuplicado, PapelInvalido,
                         SalarioForaDaFaixa, VagaFechada,
                         VagaNaoEncontrada)
from rh.folha.vinculo import VinculoEstagio
from rh.pessoas.evento_historico import TipoEvento
from rh.recrutamento.candidatura import EtapaSeletiva as E
from rh.recrutamento.vaga import StatusVaga, Vaga
from rh.solicitacao import StatusSolicitacao

DIA = date(2026, 12, 1)


@pytest.fixture
def gestora(empresa, gerente, ana):
    """A Ana, gestora do Financeiro."""

    return gerente.promover_a_gestor(ana, empresa.buscar_setor("Financeiro"))


@pytest.fixture
def vaga(empresa, analista):
    """Uma vaga externa de Analista no TI, já aberta."""

    return analista.criar_vaga(empresa.buscar_cargo("Analista"),
                               empresa.buscar_setor("TI"),
                               "Montar os painéis", hoje=DIA)


@pytest.fixture
def joao(analista):
    return analista.cadastrar_candidato("João Alves", "418.273.650-80",
                                        "joao@email.com", hoje=DIA)


def aprovar(analista, candidatura):
    """Leva a candidatura até APROVADA."""

    for etapa in (E.TRIAGEM, E.ENTREVISTA, E.APROVADA):
        analista.mover_candidatura(candidatura, etapa, hoje=DIA)


# ---------------- vagas ----------------
def test_gestor_pede_e_rh_abre(empresa, gestora, analista):
    vaga = gestora.solicitar_vaga(empresa, empresa.buscar_cargo("Analista"),
                                  "Conciliar contas", hoje=DIA)
    assert (vaga.codigo, vaga.status, vaga.setor.nome) == \
        (1, StatusVaga.SOLICITADA, "Financeiro")
    assert vaga.solicitada_por == gestora.matricula
    analista.abrir_vaga(vaga, DIA)
    assert vaga.status is StatusVaga.ABERTA
    assert [e.tipo for e in empresa.registro()[-2:]] == [TipoEvento.VAGA] * 2


def test_gestor_sem_setor_nao_pede(empresa, gerente, ana):
    sem_setor = gerente.promover_a_gestor(
        ana, empresa.buscar_setor("Financeiro"))
    sem_setor._deixar_setor()
    with pytest.raises(PapelInvalido):
        sem_setor.solicitar_vaga(empresa, empresa.buscar_cargo("Analista"),
                                 "x")


def test_vaga_fora_da_empresa(empresa, analista):
    # Uma vaga criada direto, sem passar pela empresa.
    solta = Vaga(99, empresa.buscar_cargo("Analista"),
                 empresa.buscar_setor("TI"), "x", False, DIA)
    with pytest.raises(VagaNaoEncontrada):
        analista.abrir_vaga(solta)


def test_codigos_seguidos(empresa, analista, vaga):
    outra = analista.criar_vaga(vaga.cargo, vaga.setor, "Outra", hoje=DIA)
    assert outra.codigo == 2
    assert empresa.vagas(StatusVaga.ABERTA) == [vaga, outra]
    assert empresa.buscar_vaga(2) is outra


# ---------------- candidatos ----------------
def test_cadastro_de_candidato(empresa, joao, analista):
    assert empresa.buscar_candidato("41827365080") is joao
    with pytest.raises(CpfDuplicado):
        analista.cadastrar_candidato("João", "418.273.650-80", "j@x.com")


def test_funcionario_nao_e_cadastrado_como_candidato(analista, ana):
    with pytest.raises(CandidaturaInvalida, match="menu pessoal"):
        analista.cadastrar_candidato("Ana", ana.cpf, "ana@x.com")


def test_inscrever_e_mover(analista, vaga, joao):
    c = analista.inscrever(joao, vaga, DIA)
    analista.mover_candidatura(c, E.TRIAGEM, "Ok", DIA)
    assert c.etapa is E.TRIAGEM
    assert c.historico()[-1].por == analista.matricula
    with pytest.raises(CandidaturaDuplicada):
        analista.inscrever(joao, vaga, DIA)


def test_contratacao_so_por_contratar(analista, vaga, joao):
    c = analista.inscrever(joao, vaga, DIA)
    aprovar(analista, c)
    with pytest.raises(CandidaturaInvalida, match="contratar"):
        analista.mover_candidatura(c, E.CONTRATADA)


# ---------------- contratar ----------------
def test_contratar_de_fora(empresa, analista, vaga, joao):
    c = analista.inscrever(joao, vaga, DIA)
    aprovar(analista, c)
    novo = analista.contratar(c, Decimal("4200"), date(2026, 12, 7),
                              VinculoEstagio())
    assert (novo.nome, novo.cpf, novo.email) == (joao.nome, joao.cpf,
                                                 joao.email)
    assert (novo.cargo, novo.setor) == (vaga.cargo, vaga.setor)
    assert novo.vinculo == VinculoEstagio()
    assert novo.data_admissao == date(2026, 12, 7)
    assert c.etapa is E.CONTRATADA
    assert vaga.status is StatusVaga.PREENCHIDA
    assert empresa.registro()[-1].tipo is TipoEvento.CONTRATACAO


def test_so_contrata_aprovado(analista, vaga, joao):
    c = analista.inscrever(joao, vaga, DIA)
    with pytest.raises(CandidatoNaoAprovado, match="inscrita"):
        analista.contratar(c, Decimal("4200"))


def test_salario_fora_da_faixa_nao_muda_nada(analista, vaga, joao):
    c = analista.inscrever(joao, vaga, DIA)
    aprovar(analista, c)
    with pytest.raises(SalarioForaDaFaixa):
        analista.contratar(c, Decimal("9999"))
    assert c.etapa is E.APROVADA and vaga.status is StatusVaga.ABERTA


def test_vaga_cancelada_encerra_as_candidaturas(analista, vaga, joao):
    c = analista.inscrever(joao, vaga, DIA)
    analista.cancelar_vaga(vaga, "Orçamento", DIA)
    assert c.etapa is E.ENCERRADA
    assert "Orçamento" in c.historico()[-1].observacao
    with pytest.raises(VagaFechada):
        analista.inscrever(joao, vaga, DIA)


# ---------------- candidatura interna ----------------
def test_funcionario_se_candidata_e_desiste(analista, vaga, ana):
    c = ana.candidatar(vaga, DIA)
    assert c.interna and c.candidato is ana
    assert ana.historico()[-1].tipo is TipoEvento.CANDIDATURA
    ana.desistir(c, DIA)
    assert c.etapa is E.DESISTIU


def test_nao_desiste_da_candidatura_dos_outros(analista, vaga, ana, joao):
    c = analista.inscrever(joao, vaga, DIA)
    with pytest.raises(CandidaturaInvalida, match="não é sua"):
        ana.desistir(c, DIA)


def test_nao_concorre_ao_proprio_cargo_e_setor(empresa, analista, ana):
    vaga = analista.criar_vaga(ana.cargo, ana.setor, "Mais uma", True, DIA)
    with pytest.raises(CandidaturaInvalida, match="já ocupa"):
        ana.candidatar(vaga, DIA)


def test_contratacao_interna_vira_pedido_de_reajuste(empresa, gerente,
                                                     analista, ana):
    vaga = analista.criar_vaga(empresa.buscar_cargo("Coordenador"),
                               empresa.buscar_setor("TI"), "Liderar", True,
                               DIA)
    c = ana.candidatar(vaga, DIA)
    aprovar(analista, c)
    resultado = analista.contratar(c, Decimal("6500"), DIA)
    assert resultado is ana
    # O setor muda já; o cargo e o salário esperam a gerente.
    assert ana.setor.nome == "TI"
    assert ana.cargo.nome == "Analista"
    [pedido] = empresa.reajustes_pendentes()
    assert pedido.novo_cargo.nome == "Coordenador"
    assert "vaga 1" in pedido.justificativa
    gerente.aprovar_reajuste(pedido)
    assert (ana.cargo.nome, ana.salario) == ("Coordenador", Decimal("6500"))
    assert pedido.status is StatusSolicitacao.APROVADA


def test_promocao_mantem_a_candidatura(empresa, gerente, analista, vaga,
                                       ana):
    c = ana.candidatar(vaga, DIA)
    gestora = gerente.promover_a_gestor(ana,
                                        empresa.buscar_setor("Financeiro"))
    assert c.candidato is gestora
