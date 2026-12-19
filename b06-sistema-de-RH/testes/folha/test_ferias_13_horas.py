"""Férias, 13º salário, horas extras, FGTS e folha provisória."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal as D

import pytest

from rh.excecoes import (CompetenciaInvalida, FolhaJaAprovada,
                         RegistroDePontoInvalido,
                         TabelaFiscalNaoEncontrada)
from rh.folha.calculadora import CalculadoraFolha
from rh.folha.competencia import Competencia
from rh.folha.tabelas_fiscais import PASTA_TABELAS, TabelasFiscais
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VinculoEstagio, VinculoPJ

T1, T2 = TipoFolha.DECIMO_TERCEIRO_1, TipoFolha.DECIMO_TERCEIRO_2


@pytest.fixture(scope="module")
def calculadora():
    return CalculadoraFolha(TabelasFiscais.do_ano(2026))


def linhas(holerite):
    """Descrição → valor, para conferir as linhas."""

    return {i.descricao: i.valor for i in holerite.itens()}


# ---------------- férias ----------------
@pytest.fixture
def ferias_em_marco(carla, ana):
    """20 dias de férias da Ana, de 16/03 a 04/04 de 2026, aprovados."""

    pedido = ana.solicitar_ferias(date(2026, 3, 16), 20,
                                  hoje=date(2026, 2, 1))
    carla.aprovar_ferias(ana, pedido)
    return pedido


def test_ferias_pagas_no_mes_em_que_comecam(calculadora, ana,
                                            ferias_em_marco):
    marco = linhas(calculadora.calcular_holerite(ana, Competencia(2026, 3)))
    # Trabalhou de 1 a 15: 30 - 16 dias de férias em março = 14 dias.
    assert marco["Salário (14 dias)"] == D("1866.67")
    assert marco["Férias (20 dias)"] == D("2666.67")
    assert marco["1/3 de férias"] == D("888.89")


def test_mes_seguinte_desconta_os_dias_ja_pagos(calculadora, ana,
                                                ferias_em_marco):
    abril = linhas(calculadora.calcular_holerite(ana, Competencia(2026, 4)))
    # De 1 a 4 de abril ainda são férias, já pagas em março.
    assert abril["Salário (26 dias)"] == D("3466.67")
    assert not any("Férias" in d for d in abril)


def test_estagio_tem_recesso_sem_o_terco(calculadora, davi, ana,
                                         ferias_em_marco):
    davi.alterar_vinculo(ana, VinculoEstagio())
    marco = linhas(calculadora.calcular_holerite(ana, Competencia(2026, 3)))
    assert marco["Recesso remunerado (20 dias)"] == D("2666.67")
    assert "1/3 de férias" not in marco
    assert not any(d.startswith("FGTS") for d in marco)


def test_pedido_pendente_nao_entra(calculadora, ana):
    ana.solicitar_ferias(date(2026, 3, 16), 20, hoje=date(2026, 2, 1))
    marco = linhas(calculadora.calcular_holerite(ana, Competencia(2026, 3)))
    assert "Salário" in marco and "1/3 de férias" not in marco


# ---------------- FGTS ----------------
@pytest.mark.parametrize("vinculo, fgts", [(None, D("320.00")),
                                           (VinculoEstagio(), D("0")),
                                           (VinculoPJ(), D("0"))])
def test_fgts_so_para_clt(calculadora, davi, ana, vinculo, fgts):
    if vinculo is not None:
        davi.alterar_vinculo(ana, vinculo)
    holerite = calculadora.calcular_holerite(ana, Competencia(2026, 3))
    assert holerite.total_encargos() == fgts
    # O FGTS nunca muda o líquido.
    assert holerite.liquido() == holerite.total_proventos() - \
        holerite.total_descontos()


# ---------------- 13º ----------------
@pytest.mark.parametrize("admissao, avos", [
    (date(2024, 3, 10), 12),
    (date(2026, 7, 10), 6),     # julho com 22 dias conta
    (date(2026, 7, 20), 5),     # julho com 12 dias não conta
])
def test_avos(davi, empresa, admissao, avos):
    pessoa = davi.admitir("Bia Lima", "123.456.789-09",
                          empresa.buscar_cargo("Analista"),
                          empresa.buscar_setor("TI"), D("3000"), admissao)
    assert CalculadoraFolha.avos(pessoa, 2026) == avos


def test_primeira_parcela_sem_descontos(calculadora, ana):
    h = calculadora.calcular_decimo_terceiro(ana, 2026, T1)
    assert linhas(h) == {"13º salário, adiantamento (12/12)": D("2000.00"),
                         "FGTS (8%)": D("160.00")}
    assert h.competencia == Competencia(2026, 11)


def test_segunda_parcela_com_tributos_e_adiantamento(calculadora, ana):
    h = calculadora.calcular_decimo_terceiro(ana, 2026, T2, D("2000.00"))
    itens = linhas(h)
    assert itens["13º salário (12/12)"] == D("4000.00")
    assert itens["INSS"] == D("368.60")
    # Até R$ 5.000, a redução da Lei 15.270 zera o IRRF do 13º também.
    assert "IRRF" not in itens
    assert itens["Adiantamento da 1ª parcela"] == D("2000.00")
    assert itens["FGTS (8%)"] == D("160.00")
    assert h.liquido() == D("1631.40")


@pytest.mark.parametrize("vinculo", [VinculoEstagio(), VinculoPJ()])
def test_sem_13o_para_estagio_e_pj(calculadora, davi, ana, vinculo):
    davi.alterar_vinculo(ana, vinculo)
    assert calculadora.calcular_decimo_terceiro(ana, 2026, T1) is None


def test_desligado_antes_nao_entra(calculadora, davi, ana):
    davi.desligar(ana, date(2026, 10, 31))
    assert calculadora.calcular_decimo_terceiro(ana, 2026, T1) is None


def test_folhas_do_13o_pelo_rh(empresa, carla, davi, ana):
    primeira = davi.gerar_decimo_terceiro(2026, 1, hoje=date(2026, 11, 20))
    assert (primeira.competencia, primeira.tipo) == (Competencia(2026, 11),
                                                     T1)
    # A 2ª espera a 1ª ser aprovada.
    with pytest.raises(CompetenciaInvalida, match="1ª parcela"):
        davi.gerar_decimo_terceiro(2026, 2, hoje=date(2026, 12, 10))
    carla.aprovar_folha(Competencia(2026, 11), T1)
    segunda = davi.gerar_decimo_terceiro(2026, 2, hoje=date(2026, 12, 10))
    adiantamentos = {h.matricula: linhas(h)["Adiantamento da 1ª parcela"]
                     for h in segunda.holerites()}
    assert adiantamentos[ana.matricula] == D("2000.00")
    # A mensal e o 13º do mesmo mês convivem.
    assert empresa.folha_de(Competencia(2026, 11)) is None
    assert empresa.folha_de(Competencia(2026, 11), T1) is primeira
    assert "13º salário, 2ª parcela" in str(segunda)


def test_parcela_errada_ou_mes_errado(davi):
    with pytest.raises(CompetenciaInvalida):
        davi.gerar_decimo_terceiro(2026, 3, hoje=date(2026, 12, 10))
    with pytest.raises(CompetenciaInvalida, match="mês 11"):
        davi.gerar_folha(Competencia(2026, 10), hoje=date(2026, 12, 10),
                         tipo=T1)


# ---------------- horas extras ----------------
def trabalhar_dez_horas(funcionario, dias=5):
    """Os últimos dias úteis antes de hoje, com 10 horas cada (2 a
    mais que a jornada)."""

    dia = date.today() - timedelta(days=1)
    feitos = []
    while len(feitos) < dias:
        if dia.weekday() < 5:
            feitos.append(dia)
        dia -= timedelta(days=1)
    funcionario._ponto._restaurar(min(feitos), [], {})
    for dia in sorted(feitos):
        for hora in (8, 12, 13, 19):
            funcionario.bater_ponto(
                datetime.combine(dia, time(hora)).astimezone())


def test_pagar_horas_extras(davi, ana, calculadora):
    trabalhar_dez_horas(ana)
    assert ana.saldo_banco_de_horas() == timedelta(hours=10)
    mes = Competencia.de_data(date.today())
    pagamento = davi.pagar_horas_extras(ana, timedelta(hours=2), mes)
    # 4.000 / 220 × 1,5 × 2 horas.
    assert pagamento.valor(ana.salario) == D("54.55")
    assert ana.saldo_banco_de_horas() == timedelta(hours=8)
    itens = linhas(calculadora.calcular_holerite(ana, mes))
    assert itens["Horas extras 50% (2h00)"] == D("54.55")


def test_nao_paga_mais_do_que_o_banco_tem(davi, ana):
    trabalhar_dez_horas(ana, dias=1)
    with pytest.raises(RegistroDePontoInvalido, match="tem só 2h00"):
        davi.pagar_horas_extras(ana, timedelta(hours=3))


def test_pj_nao_tem_hora_extra(davi, ana):
    davi.alterar_vinculo(ana, VinculoPJ())
    with pytest.raises(RegistroDePontoInvalido, match="não tem hora"):
        davi.pagar_horas_extras(ana, timedelta(hours=1))


def test_folha_aprovada_nao_recebe_horas(carla, davi, ana):
    trabalhar_dez_horas(ana)
    mes = Competencia(2026, 10)
    davi.gerar_folha(mes)
    carla.aprovar_folha(mes)
    with pytest.raises(FolhaJaAprovada):
        davi.pagar_horas_extras(ana, timedelta(hours=1), mes)


# ---------------- folha provisória ----------------
def test_tabela_mais_recente(tmp_path):
    # Uma pasta só com a tabela de 2026.
    (tmp_path / "2026.json").write_text(
        (PASTA_TABELAS / "2026.json").read_text(encoding="utf-8"),
        encoding="utf-8")
    assert TabelasFiscais.mais_recente_ate(2028, tmp_path).ano == 2026
    with pytest.raises(TabelaFiscalNaoEncontrada):
        TabelasFiscais.mais_recente_ate(2025, tmp_path)


def test_folha_provisoria_nao_pode_ser_aprovada(carla, davi, ana):
    futuro = Competencia(2099, 1)
    with pytest.raises(TabelaFiscalNaoEncontrada):
        davi.gerar_folha(futuro, hoje=date(2099, 1, 20))
    folha = davi.gerar_folha(futuro, hoje=date(2099, 1, 20),
                             provisoria=True)
    assert folha.provisoria and folha.tabela_ano < 2099
    assert "provisória" in str(folha)
    with pytest.raises(TabelaFiscalNaoEncontrada, match="Crie as de 2099"):
        carla.aprovar_folha(futuro)
