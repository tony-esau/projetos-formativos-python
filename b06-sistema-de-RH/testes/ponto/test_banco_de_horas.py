from datetime import date, datetime, timedelta, timezone

import pytest

from rh.excecoes import RegistroDePontoInvalido
from rh.ponto.banco_de_horas import BancoDeHoras
from rh.ponto.registro_ponto import TipoRegistro

FUSO = timezone(timedelta(hours=-3))
SEGUNDA = date(2026, 12, 7)
TERCA, QUARTA, QUINTA, SEXTA = (SEGUNDA + timedelta(days=n)
                                for n in range(1, 5))
SABADO = SEGUNDA + timedelta(days=5)


def as_(dia: date, hora: int, minuto: int = 0) -> datetime:
    """Um momento no dia dado, no fuso de Brasília."""

    return datetime(dia.year, dia.month, dia.day, hora, minuto,
                    tzinfo=FUSO)


def dia_normal(banco: BancoDeHoras, dia: date, saida: int = 17,
               minuto: int = 0):
    """Bate as quatro batidas de um dia: 8h, 12h, 13h e a saída."""

    for momento in (as_(dia, 8), as_(dia, 12), as_(dia, 13),
                    as_(dia, saida, minuto)):
        banco.registrar(momento)


@pytest.fixture
def banco():
    return BancoDeHoras(SEGUNDA)


def test_entrada_e_saida_se_alternam(banco):
    assert banco.proximo_tipo() is TipoRegistro.ENTRADA
    primeiro = banco.registrar(as_(SEGUNDA, 8))
    assert primeiro.tipo is TipoRegistro.ENTRADA
    assert str(primeiro) == "Entrada 08:00"
    assert banco.registrar(as_(SEGUNDA, 12)).tipo is TipoRegistro.SAIDA
    assert banco.proximo_tipo() is TipoRegistro.ENTRADA


@pytest.mark.parametrize("momento, trecho", [
    (as_(SEGUNDA - timedelta(days=1), 8), "começa em"),
    (datetime.now(FUSO) + timedelta(hours=1), "futuro"),
])
def test_batidas_fora_do_permitido(banco, momento, trecho):
    with pytest.raises(RegistroDePontoInvalido, match=trecho):
        banco.registrar(momento)


def test_batida_antes_da_ultima(banco):
    banco.registrar(as_(SEGUNDA, 8))
    with pytest.raises(RegistroDePontoInvalido, match="depois da última"):
        banco.registrar(as_(SEGUNDA, 7))


def test_saida_em_outro_dia(banco):
    banco.registrar(as_(SEGUNDA, 8))
    with pytest.raises(RegistroDePontoInvalido, match="entrada sem saída"):
        banco.registrar(as_(TERCA, 8))


def test_horas_trabalhadas(banco):
    dia_normal(banco, SEGUNDA, 18, 30)
    assert banco.horas_trabalhadas(SEGUNDA) == timedelta(hours=9,
                                                         minutes=30)


def test_entrada_sem_saida_nao_conta(banco):
    banco.registrar(as_(SEGUNDA, 8))
    banco.registrar(as_(SEGUNDA, 12))
    banco.registrar(as_(SEGUNDA, 13))
    assert banco.horas_trabalhadas(SEGUNDA) == timedelta(hours=4)


def test_registros_de_um_dia(banco):
    dia_normal(banco, SEGUNDA)
    dia_normal(banco, TERCA)
    assert len(banco.registros()) == 8
    assert len(banco.registros(TERCA)) == 4


def test_faltas_so_em_dias_uteis_e_depois_do_inicio(banco):
    dia_normal(banco, SEGUNDA)
    dia_normal(banco, QUARTA)
    faltas = banco.faltas(SEGUNDA - timedelta(days=7), SABADO)
    assert faltas == [TERCA, QUINTA, SEXTA]


def test_saldo_nao_desconta_as_faltas(banco):
    dia_normal(banco, SEGUNDA, 18, 30)      # +1h30
    dia_normal(banco, TERCA, 16)            # -1h00
    # quarta a sexta: faltas, que ficam fora do banco de horas
    assert banco.saldo(SEGUNDA, SEXTA) == timedelta(minutes=30)


def test_trabalho_no_fim_de_semana_vira_saldo(banco):
    dia_normal(banco, SABADO)
    assert banco.saldo(SABADO, SABADO) == timedelta(hours=8)


def test_dispensa_tira_a_cobranca(banco):
    def ferias_na_semana(dia):
        """Dispensado de terça a sexta."""

        return TERCA <= dia <= SEXTA

    dia_normal(banco, SEGUNDA)
    assert banco.faltas(SEGUNDA, SEXTA, ferias_na_semana) == []
    assert banco.horas_esperadas(TERCA, ferias_na_semana) == timedelta()


def test_justificar_falta(banco):
    banco.justificar_falta(TERCA, "  Atestado médico ")
    assert banco.justificativas() == {TERCA: "Atestado médico"}
    assert TERCA not in banco.faltas(SEGUNDA, SEXTA)


@pytest.mark.parametrize("dia, motivo, trecho", [
    (TERCA, " ", "motivo"),
    (SABADO, "x", "não é um dia de trabalho"),
    (SEGUNDA - timedelta(days=7), "x", "não é um dia de trabalho"),
])
def test_justificativas_recusadas(banco, dia, motivo, trecho):
    with pytest.raises(RegistroDePontoInvalido, match=trecho):
        banco.justificar_falta(dia, motivo)


def test_nao_justifica_dia_com_batidas(banco):
    dia_normal(banco, SEGUNDA)
    with pytest.raises(RegistroDePontoInvalido, match="houve batidas"):
        banco.justificar_falta(SEGUNDA, "x")


def test_justificativas_devolve_uma_copia(banco):
    banco.justificar_falta(TERCA, "x")
    banco.justificativas().clear()
    assert len(banco.justificativas()) == 1
