"""Ponto ligado às pessoas: batidas, faltas, saldo e férias."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest

from rh.excecoes import (FuncionarioDesligado, PapelInvalido,
                         RegistroDePontoInvalido)
from rh.pessoas.evento_historico import TipoEvento
from rh.solicitacao import StatusSolicitacao

HOJE = date.today()
ONTEM = HOJE - timedelta(days=1)
# Uma segunda-feira de pelo menos duas semanas atrás.
INICIO = HOJE - timedelta(days=14 + HOJE.weekday())


def em(dia: date, hora: int, minuto: int = 0) -> datetime:
    """Um momento no dia dado, no fuso do computador."""

    return datetime.combine(dia, time(hora, minuto)).astimezone()


def trabalhar(funcionario, dia: date, saida: int = 17):
    """As quatro batidas de um dia de trabalho."""

    for hora in (8, 12, 13, saida):
        funcionario.bater_ponto(em(dia, hora))


def dias_uteis(inicio: date, fim: date) -> list[date]:
    """Os dias de segunda a sexta entre inicio e fim."""

    total = (fim - inicio).days + 1
    return [inicio + timedelta(days=n) for n in range(total)
            if (inicio + timedelta(days=n)).weekday() < 5]


@pytest.fixture
def ana(ana):
    """A Ana da conftest, com o ponto controlado desde INICIO."""

    ana._ponto._restaurar(INICIO, [], {})
    return ana


def test_admissao_nova_comeca_o_ponto_no_cadastro(analista, empresa):
    bruno = analista.admitir("Bruno Reis", "987.654.321-00",
                             empresa.buscar_cargo("Analista"),
                             empresa.buscar_setor("TI"), Decimal("4000"),
                             date(2020, 1, 6))
    assert bruno._ponto.inicio == HOJE
    assert bruno.faltas() == []


def test_bater_ponto_alterna(ana):
    trabalhar(ana, INICIO)
    tipos = [r.tipo.name for r in ana.registros_ponto(INICIO)]
    assert tipos == ["ENTRADA", "SAIDA", "ENTRADA", "SAIDA"]
    assert ana.horas_trabalhadas(INICIO) == timedelta(hours=8)


def test_faltas_ate_ontem(ana):
    for dia in dias_uteis(INICIO, ONTEM)[1:]:
        trabalhar(ana, dia)
    assert ana.faltas() == [INICIO]


def test_saldo_do_banco_de_horas(ana):
    trabalhar(ana, INICIO, saida=19)        # +2h
    trabalhar(ana, INICIO + timedelta(days=1), saida=16)   # -1h
    for dia in dias_uteis(INICIO + timedelta(days=2), ONTEM):
        trabalhar(ana, dia)
    assert ana.saldo_banco_de_horas() == timedelta(hours=1)


def test_nao_bate_ponto_de_ferias(ana):
    ferias = ana._ferias._restaurar(date(2024, 3, 10), INICIO, 10,
                                    INICIO - timedelta(days=30))
    ferias._restaurar_status(StatusSolicitacao.APROVADA, None, 1, None)
    with pytest.raises(RegistroDePontoInvalido, match="de férias"):
        ana.bater_ponto(em(INICIO, 8))
    # Os dias de férias não viram falta.
    assert INICIO not in ana.faltas()


def test_desligado_nao_bate_ponto(analista, ana):
    analista.desligar(ana, ONTEM)
    with pytest.raises(FuncionarioDesligado):
        ana.bater_ponto()


def test_faltas_param_no_desligamento(analista, ana):
    desligamento = INICIO + timedelta(days=1)
    analista.desligar(ana, desligamento)
    assert ana.faltas() == [INICIO, desligamento]


# ---------------- faltas e férias (CLT, art. 130) ----------------
def test_faltas_diminuem_os_dias_de_ferias(ana):
    # Ponto controlado nas duas últimas semanas do 1º período
    # (10/03/2024 a 09/03/2025): 10 dias úteis sem batida.
    ana._ponto._restaurar(date(2025, 2, 24), [], {})
    [primeiro, *_] = ana.periodos_aquisitivos()
    assert primeiro.faltas() == 10
    assert primeiro.dias_direito == 24


def test_justificar_devolve_os_dias(gerente, empresa, ana):
    ana._ponto._restaurar(date(2025, 2, 24), [], {})
    promovida = gerente.promover_a_gestor(ana,
                                          empresa.buscar_setor("TI"))
    # Depois da promoção, as faltas são contadas pelo objeto novo.
    for dia in dias_uteis(date(2025, 2, 24), date(2025, 2, 28)):
        promovida._justificar_falta(dia, "Atestado")
    [primeiro, *_] = promovida.periodos_aquisitivos()
    assert primeiro.faltas() == 5
    assert primeiro.dias_direito == 30


# ---------------- o gestor justifica ----------------
@pytest.fixture
def gestora(empresa, gerente, analista):
    """Uma gestora do Financeiro, onde a Ana trabalha."""

    carol = analista.admitir("Carol Dias", "987.654.321-00",
                             empresa.buscar_cargo("Coordenador"),
                             empresa.buscar_setor("RH"), Decimal("7000"))
    return gerente.promover_a_gestor(carol,
                                     empresa.buscar_setor("Financeiro"))


def test_gestor_justifica_falta_da_equipe(gestora, ana):
    gestora.justificar_falta(ana, INICIO, "Consulta médica")
    assert INICIO not in ana.faltas()
    evento = ana.historico()[-1]
    assert evento.tipo is TipoEvento.PONTO
    assert evento.registrado_por == gestora.matricula
    assert "Consulta médica" in evento.descricao


def test_gestor_nao_justifica_fora_da_equipe(gestora, analista):
    with pytest.raises(PapelInvalido):
        gestora.justificar_falta(analista, INICIO, "x")


def test_promocao_mantem_o_ponto(empresa, gerente, ana):
    trabalhar(ana, INICIO)
    promovida = gerente.promover_a_gestor(ana,
                                          empresa.buscar_setor("TI"))
    assert len(promovida.registros_ponto(INICIO)) == 4
    assert promovida.faltas() == ana.faltas()


# ---------------- batida lançada pelo RH ----------------
def test_rh_lanca_a_saida_esquecida(analista, ana):
    ana.bater_ponto(em(INICIO, 8))
    registro = analista.lancar_batida(ana, em(INICIO, 17))
    assert registro.tipo.name == "SAIDA"
    assert ana.horas_trabalhadas(INICIO) == timedelta(hours=9)
    evento = ana.historico()[-1]
    assert evento.tipo is TipoEvento.PONTO
    assert evento.registrado_por == analista.matricula
    assert "Batida lançada pelo RH" in evento.descricao


def test_ninguem_lanca_no_proprio_ponto(analista):
    with pytest.raises(PapelInvalido, match="próprio ponto"):
        analista.lancar_batida(analista, em(HOJE, 8))
