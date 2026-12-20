from datetime import date

from rh.folha.folha_pagamento import StatusFolha
from rh.folha.tipo_folha import TipoFolha
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor
from rh.recrutamento.vaga import StatusVaga

from interface.exemplo import (MAIS_PESSOAS, _mes_da_folha_de_exemplo,
                               empresa_de_exemplo)


def test_empresa_de_exemplo_pequena():
    empresa = empresa_de_exemplo(completa=False)
    assert len(empresa.funcionarios()) == 8
    assert len(empresa) == 7
    assert isinstance(empresa.buscar_por_matricula(1), GerenteRH)
    ana = empresa.buscar_por_matricula(4)
    assert isinstance(ana, Gestor)
    assert empresa.buscar_setor("TI").gestor is ana


def test_cada_chamada_cria_uma_empresa_nova():
    assert empresa_de_exemplo(completa=False) is not \
        empresa_de_exemplo(completa=False)


# ---------------- a empresa completa ----------------
def test_completa_mantem_as_oito_primeiras_matriculas():
    pequena = empresa_de_exemplo(completa=False)
    completa = empresa_de_exemplo()
    for matricula in range(1, 9):
        assert completa.buscar_por_matricula(matricula).nome == \
            pequena.buscar_por_matricula(matricula).nome


def test_completa_tem_mais_gente_setores_e_gestores():
    empresa = empresa_de_exemplo()
    # As 8 do começo, as da lista e quem foi contratado pela vaga.
    assert len(empresa.funcionarios()) == 8 + len(MAIS_PESSOAS) + 1
    assert len(empresa.setores()) == 6
    gestores = [s.nome for s in empresa.setores() if s.gestor]
    assert sorted(gestores) == ["Marketing", "Suporte", "TI"]
    desligados = [f.nome for f in empresa.funcionarios() if not f.ativo]
    assert sorted(desligados) == ["Gustavo Prado", "Hugo Siqueira",
                                  "Tiago Barros"]


def test_completa_tem_as_folhas_do_ano_pagas():
    empresa = empresa_de_exemplo()
    mes = _mes_da_folha_de_exemplo()
    mensais = empresa.folhas(TipoFolha.MENSAL)
    assert [f.competencia.mes for f in mensais] == \
        list(range(1, mes.mes + 1))
    assert all(f.status is StatusFolha.PAGA for f in empresa.folhas())


def test_completa_tem_recrutamento_em_todas_as_situacoes():
    empresa = empresa_de_exemplo()
    situacoes = {v.status for v in empresa.vagas()}
    assert {StatusVaga.PREENCHIDA, StatusVaga.ABERTA,
            StatusVaga.SOLICITADA, StatusVaga.CANCELADA} <= situacoes
    contratado = empresa.funcionarios()[-1]
    assert contratado.nome == "Gabriel Lima"
    assert contratado.data_admissao < date.today()


def test_completa_tem_avaliacoes_metas_e_treinamentos():
    empresa = empresa_de_exemplo()
    ativos = empresa.funcionarios_ativos()
    ano_passado = date.today().year - 1
    avaliados = [f for f in ativos if f.avaliacao_do_ano(ano_passado)]
    assert len(avaliados) >= 15
    assert sum(len(f.metas()) for f in ativos) >= 10
    assert sum(len(f.treinamentos()) for f in ativos) >= 15


def test_completa_tem_rescisoes_e_volta_igual_do_arquivo(tmp_path):
    from rh.armazenamento.json_empresa import carregar, salvar

    empresa = empresa_de_exemplo()
    salvar(empresa, tmp_path / "empresa.json")
    lida = carregar(tmp_path / "empresa.json")
    for matricula in (19, 28):           # Tiago e Hugo
        assert lida.buscar_por_matricula(matricula).rescisao == \
            empresa.buscar_por_matricula(matricula).rescisao is not None
    # O Gustavo, da empresa pequena, saiu sem o cálculo.
    assert lida.buscar_por_matricula(7).rescisao is None
