"""Quem fez cada mudança, e o registro de mudanças da empresa."""

from datetime import date
from decimal import Decimal

import pytest

from rh.excecoes import SalarioForaDaFaixa
from rh.pessoas.evento_historico import TipoEvento


def ultimo(funcionario):
    """O evento mais recente do histórico."""

    return funcionario.historico()[-1]


# ---------------- quem fez, no histórico da pessoa ----------------
def test_admissao_guarda_quem_admitiu(analista, ana):
    assert ana.historico()[0].registrado_por == analista.matricula


def test_mudancas_do_rh_guardam_quem_fez(empresa, analista, ana):
    analista.reajustar_salario(ana, Decimal("4500"))
    assert ultimo(ana).registrado_por == analista.matricula
    analista.alterar_cargo(ana, empresa.buscar_cargo("Coordenador"),
                           Decimal("6500"))
    assert ultimo(ana).registrado_por == analista.matricula
    analista.transferir(ana, empresa.buscar_setor("TI"))
    assert ultimo(ana).registrado_por == analista.matricula
    analista.desligar(ana, date(2026, 6, 30))
    assert ultimo(ana).registrado_por == analista.matricula


def test_reajuste_direto_fica_sem_autor(ana):
    # O setter não tem como saber quem fez; por isso o RH usa _reajustar.
    ana.salario = Decimal("4500")
    assert ultimo(ana).registrado_por is None


def test_promocao_guarda_quem_promoveu(empresa, gerente, ana):
    gestor = gerente.promover_a_gestor(ana,
                                       empresa.buscar_setor("Financeiro"))
    assert ultimo(gestor).tipo is TipoEvento.PROMOCAO
    assert ultimo(gestor).registrado_por == gerente.matricula


# ---------------- senha e contato ----------------
def test_senha_criada_e_trocada_sem_mostrar_a_senha(ana):
    ana.definir_senha("segredo1")
    ana.definir_senha("outra123", atual="segredo1")
    eventos = [e for e in ana.historico() if e.tipo is TipoEvento.SENHA]
    assert [e.descricao for e in eventos] == ["Senha criada",
                                              "Senha trocada"]
    assert all(e.registrado_por == ana.matricula for e in eventos)
    assert "segredo1" not in str(ana.historico())


def test_senha_apagada_pelo_rh(analista, ana):
    ana.definir_senha("segredo1")
    analista.redefinir_senha(ana)
    assert ultimo(ana).descricao == "Senha apagada pelo RH"
    assert ultimo(ana).registrado_por == analista.matricula


def test_contato_registra_so_os_campos(ana):
    ana.atualizar_contato(email="ana.nova@empresa.com")
    assert ultimo(ana).tipo is TipoEvento.CONTATO
    assert ultimo(ana).descricao == "Contato atualizado: e-mail"
    assert "ana.nova" not in ultimo(ana).descricao
    ana.atualizar_contato(email="ana.nova@empresa.com",
                          telefone="(88) 99999-1234")
    assert ultimo(ana).descricao == "Contato atualizado: telefone"


def test_contato_igual_nao_registra(ana):
    total = len(ana.historico())
    ana.atualizar_contato()
    assert len(ana.historico()) == total


# ---------------- registro da empresa ----------------
def test_empresa_comeca_sem_registro(empresa):
    assert empresa.registro() == []


def test_cadastros_vao_para_o_registro(empresa, analista):
    analista.cadastrar_setor("Compras")
    analista.cadastrar_cargo("Caixa", Decimal("1600"), Decimal("2200"))
    tipos = [e.tipo for e in empresa.registro()]
    assert tipos == [TipoEvento.CADASTRO_DE_SETOR,
                     TipoEvento.CADASTRO_DE_CARGO]
    assert empresa.registro()[1].descricao == (
        "Cargo Caixa cadastrado, com faixa de R$ 1.600,00 a R$ 2.200,00")
    assert all(e.registrado_por == analista.matricula
               for e in empresa.registro())


def test_faixa_salarial_registra_antes_e_depois(empresa, gerente):
    gerente.definir_faixa_salarial(empresa.buscar_cargo("Analista"),
                                   Decimal("3500"), Decimal("5500"))
    [evento] = empresa.registro()
    assert evento.descricao == ("Cargo Analista: faixa de R$ 3.000,00 a "
                                "R$ 5.000,00 para R$ 3.500,00 a "
                                "R$ 5.500,00")


def test_faixa_recusada_nao_registra(empresa, gerente, ana):
    cargo = empresa.buscar_cargo("Analista")
    with pytest.raises(SalarioForaDaFaixa):
        gerente.definir_faixa_salarial(cargo, Decimal("4500"),
                                       Decimal("6000"))
    assert empresa.registro() == []


def test_troca_de_gestor_fica_no_registro(empresa, gerente, analista,
                                          ana):
    financeiro = empresa.buscar_setor("Financeiro")
    bruno = analista.admitir("Bruno Reis", "987.654.321-00",
                             empresa.buscar_cargo("Analista"), financeiro,
                             Decimal("4200"))
    gerente.promover_a_gestor(ana, financeiro)
    gerente.promover_a_gestor(bruno, financeiro)
    descricoes = [e.descricao for e in empresa.registro()]
    assert descricoes == [
        "Ana Souza passou a gerenciar o setor Financeiro (promoção)",
        "Bruno Reis passou a gerenciar o setor Financeiro, no lugar de "
        "Ana Souza (promoção)",
    ]


def test_gestor_desligado_deixa_registro(empresa, gerente, analista, ana):
    gestor = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    analista.desligar(gestor, date(2026, 6, 30))
    assert empresa.registro()[-1].descricao == (
        "Setor TI ficou sem gestor: Ana Souza foi desligado(a)")


def test_registro_devolve_uma_copia(empresa, analista):
    analista.cadastrar_setor("Compras")
    empresa.registro().clear()
    assert len(empresa.registro()) == 1
