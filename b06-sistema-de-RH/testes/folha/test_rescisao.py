from datetime import date, datetime
from decimal import Decimal as D

import pytest

from rh.armazenamento.json_empresa import (rescisao_de_dict,
                                           rescisao_para_dict)
from rh.datas import somar_meses
from rh.excecoes import RescisaoInvalida
from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.rescisao import (MotivoRescisao as M, avos_do_ano,
                               dias_de_aviso, meses_contados)
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VinculoEstagio, VinculoPJ
from rh.solicitacao import StatusSolicitacao

SAIDA = date(2026, 6, 20)
JUNHO = Competencia(2026, 6)


def valores(rescisao) -> dict:
    """Descrição → valor, para conferir item por item."""

    return {i.descricao: i.valor for i in rescisao.itens}


# ---------------- contas de apoio ----------------
@pytest.mark.parametrize("dia, meses, esperado", [
    (date(2026, 1, 31), 1, date(2026, 2, 28)),
    (date(2024, 1, 31), 1, date(2024, 2, 29)),
    (date(2026, 11, 15), 3, date(2027, 2, 15)),
])
def test_somar_meses(dia, meses, esperado):
    assert somar_meses(dia, meses) == esperado


@pytest.mark.parametrize("admissao, saida, dias", [
    (date(2026, 1, 5), date(2026, 6, 20), 30),
    (date(2024, 3, 10), date(2026, 6, 20), 36),
    (date(2024, 6, 21), date(2026, 6, 20), 33),     # 1 ano, não 2
    (date(1990, 1, 1), date(2026, 6, 20), 90),      # o máximo
])
def test_dias_de_aviso(admissao, saida, dias):
    assert dias_de_aviso(admissao, saida) == dias


@pytest.mark.parametrize("inicio, fim, meses", [
    (date(2026, 3, 10), date(2026, 7, 26), 5),      # 4 meses e 17 dias
    (date(2026, 3, 10), date(2026, 6, 20), 3),      # 3 meses e 11 dias
    (date(2026, 3, 10), date(2026, 3, 9), 0),
])
def test_meses_contados(inicio, fim, meses):
    assert meses_contados(inicio, fim) == meses


def test_avos_do_ano():
    assert avos_do_ano(date(2024, 3, 10), date(2026, 7, 26)) == 7
    assert avos_do_ano(date(2026, 5, 20), date(2026, 7, 10)) == 1


# ---------------- os motivos ----------------
def test_dispensa_sem_justa_causa(davi, ana):
    rescisao = davi.calcular_rescisao(ana, SAIDA, M.SEM_JUSTA_CAUSA)
    assert (rescisao.aviso_indenizado, rescisao.dias_de_aviso,
            rescisao.data_projetada) == (True, 36, date(2026, 7, 26))
    v = valores(rescisao)
    assert v["Salário (20 dias)"] == D("2666.67")
    assert v["Aviso prévio indenizado (36 dias)"] == D("4800.00")
    # O 1º período passou do prazo de gozo: em dobro.
    assert v["Férias vencidas em dobro (30 dias, de 10/03/2024)"] == \
        D("8000.00")
    assert v["Férias vencidas (30 dias, de 10/03/2025)"] == D("4000.00")
    assert v["Férias proporcionais (5/12)"] == D("1666.67")
    assert v["1/3 de férias proporcionais"] == D("555.56")
    assert v["13º salário proporcional (7/12)"] == D("2333.33")
    assert "INSS sobre o 13º" in v
    # FGTS do saldo, do aviso e do 13º (784,00) vezes 40%.
    assert v["Multa de 40% do FGTS"] == D("313.60")
    assert rescisao.liquido() == (rescisao.total_proventos()
                                  - rescisao.total_descontos())
    assert "Dispensa sem justa causa em 20/06/2026" in str(rescisao)


def test_pedido_de_demissao(davi, ana):
    rescisao = davi.calcular_rescisao(ana, SAIDA, M.PEDIDO_DE_DEMISSAO,
                                      aviso_indenizado=True)
    v = valores(rescisao)
    assert not rescisao.aviso_indenizado
    assert not any("Aviso" in d or "Multa" in d for d in v)
    assert v["Férias proporcionais (3/12)"] == D("1000.00")
    assert v["13º salário proporcional (6/12)"] == D("2000.00")


def test_justa_causa_perde_os_proporcionais(davi, ana):
    v = valores(davi.calcular_rescisao(ana, SAIDA, M.JUSTA_CAUSA))
    assert not any("proporcion" in d or "13º" in d or "Aviso" in d
                   for d in v)
    assert "Férias vencidas (30 dias, de 10/03/2025)" in v


def test_acordo_tem_metade_do_aviso_e_da_multa(davi, ana):
    rescisao = davi.calcular_rescisao(ana, SAIDA, M.ACORDO)
    v = valores(rescisao)
    assert rescisao.dias_de_aviso == 18
    assert v["Aviso prévio indenizado (18 dias)"] == D("2400.00")
    assert "Multa de 20% do FGTS" in v


def test_aviso_trabalhado_nao_projeta(davi, ana):
    rescisao = davi.calcular_rescisao(ana, SAIDA, M.SEM_JUSTA_CAUSA,
                                      aviso_indenizado=False)
    assert rescisao.data_projetada == SAIDA
    assert "13º salário proporcional (6/12)" in valores(rescisao)


def test_ferias_ja_tiradas_saem_da_conta(davi, ana):
    [primeiro, *_] = ana.periodos_aquisitivos(SAIDA)
    tiradas = ana._ferias._restaurar(primeiro.inicio, date(2025, 7, 7), 20,
                                     date(2025, 6, 1))
    tiradas._restaurar_status(StatusSolicitacao.APROVADA, None, 1, None)
    v = valores(davi.calcular_rescisao(ana, SAIDA, M.PEDIDO_DE_DEMISSAO))
    assert v["Férias vencidas em dobro (10 dias, de 10/03/2024)"] == \
        D("2666.66")


def test_estagio_e_pj(davi, ana):
    davi.alterar_vinculo(ana, VinculoEstagio())
    v = valores(davi.calcular_rescisao(ana, SAIDA, M.SEM_JUSTA_CAUSA))
    assert "Recesso remunerado proporcional (3/12)" in v
    assert not any(d.startswith(("1/3", "13º", "Aviso", "Multa", "FGTS"))
                   for d in v)
    davi.alterar_vinculo(ana, VinculoPJ())
    v = valores(davi.calcular_rescisao(ana, SAIDA, M.SEM_JUSTA_CAUSA))
    assert list(v) == ["Valor do contrato (20 dias)"]


def test_adiantamento_do_13_e_descontado(davi, carla, ana):
    davi.gerar_decimo_terceiro(2026, 1)
    carla.aprovar_folha(Competencia(2026, 11), TipoFolha.DECIMO_TERCEIRO_1)
    v = valores(davi.calcular_rescisao(ana, date(2026, 12, 15),
                                       M.PEDIDO_DE_DEMISSAO))
    assert v["13º salário proporcional (12/12)"] == D("4000.00")
    assert v["Adiantamento do 13º (1ª parcela)"] == D("2000.00")
    assert v["FGTS (8%) sobre o 13º"] == D("160.00")


# ---------------- a rescisão e a folha ----------------
def test_rescindir_desliga_e_tira_o_saldo_da_folha(davi, ana):
    rescisao = davi.rescindir(ana, SAIDA, M.SEM_JUSTA_CAUSA,
                              agora=datetime(2026, 6, 20, 17))
    assert not ana.ativo and ana.data_desligamento == SAIDA
    assert ana.rescisao is rescisao and rescisao.calculada_por == 2
    assert "Rescisão: Dispensa sem justa causa" in \
        ana.historico()[-1].descricao
    calculadora = CalculadoraFolha(TabelasFiscais.do_ano(2026))
    assert calculadora.calcular_holerite(ana, JUNHO) is None
    assert calculadora.calcular_holerite(ana, Competencia(2026, 5))


def test_folha_ja_aprovada_fica_com_o_saldo(davi, carla, ana):
    davi.gerar_folha(JUNHO, hoje=date(2026, 6, 30))
    carla.aprovar_folha(JUNHO)
    rescisao = davi.calcular_rescisao(ana, SAIDA, M.PEDIDO_DE_DEMISSAO)
    assert not rescisao.saldo_na_rescisao
    assert not any(d.startswith("Salário") for d in valores(rescisao))


def test_saida_antes_de_uma_folha_aprovada(davi, carla, ana):
    davi.gerar_folha(Competencia(2026, 7), hoje=date(2026, 7, 31))
    carla.aprovar_folha(Competencia(2026, 7))
    with pytest.raises(RescisaoInvalida, match="07/2026 já foi aprovada"):
        davi.calcular_rescisao(ana, SAIDA, M.PEDIDO_DE_DEMISSAO)


def test_datas_e_pessoas_invalidas(davi, ana):
    with pytest.raises(RescisaoInvalida, match="antes da admissão"):
        davi.calcular_rescisao(ana, date(2020, 1, 1), M.JUSTA_CAUSA)
    davi.rescindir(ana, SAIDA, M.JUSTA_CAUSA)
    with pytest.raises(RescisaoInvalida, match="já foi desligado"):
        davi.calcular_rescisao(ana, SAIDA, M.JUSTA_CAUSA)


def test_json_guarda_a_rescisao_como_foi(davi, ana):
    rescisao = davi.rescindir(ana, SAIDA, M.ACORDO,
                              agora=datetime(2026, 6, 20, 17, 5))
    assert rescisao_de_dict(rescisao_para_dict(rescisao)) == rescisao
