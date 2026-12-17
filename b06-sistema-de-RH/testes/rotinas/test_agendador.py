from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest

from rh.datas import somar_anos
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH
from rh.rotinas.agendador import AgendadorRotinas
from rh.rotinas.alerta import Alerta, TipoAlerta

HOJE = date.today()
ONTEM = HOJE - timedelta(days=1)
# Admissão escolhida para o 1º período já ter vencido e o prazo do 2º
# acabar daqui a 29 dias.
ADMISSAO_ANTIGA = somar_anos(HOJE, -3) + timedelta(days=30)


def dia_que_pode_comecar(depois_de: int) -> date:
    """O primeiro dia, a partir de hoje + depois_de, que não é sexta nem
    sábado (as férias não podem começar nesses dias).
    """

    dia = HOJE + timedelta(days=depois_de)
    while dia.weekday() in (4, 5):
        dia += timedelta(days=1)
    return dia


@pytest.fixture
def empresa():
    empresa = Empresa("Teste")
    for nome in ("RH", "TI"):
        empresa.adicionar_setor(Setor(nome))
    empresa.adicionar_cargo(Cargo("Analista", Decimal("3000"),
                                  Decimal("8000")))
    return empresa


@pytest.fixture
def davi(empresa):
    """O analista de RH, admitido hoje (sem alertas próprios)."""

    davi = AnalistaRH(empresa, "Davi Melo", "390.533.447-05", 1,
                      empresa.buscar_cargo("Analista"),
                      empresa.buscar_setor("RH"), Decimal("4000"))
    empresa.adicionar_funcionario(davi)
    return davi


@pytest.fixture
def antiga(empresa, davi):
    """Alguém com 3 anos de casa e nenhuma férias tirada."""

    return davi.admitir("Ana Souza", "529.982.247-25",
                        empresa.buscar_cargo("Analista"),
                        empresa.buscar_setor("TI"), Decimal("4000"),
                        ADMISSAO_ANTIGA)


@pytest.fixture
def novata(empresa, davi):
    """Alguém admitida hoje, com o ponto controlado há 10 dias."""

    novata = davi.admitir("Helena Rocha", "543.231.948-97",
                          empresa.buscar_cargo("Analista"),
                          empresa.buscar_setor("TI"), Decimal("4000"))
    novata._ponto._restaurar(HOJE - timedelta(days=10), [], {})
    return novata


def tipos(alertas: list[Alerta]) -> list[TipoAlerta]:
    """Os tipos dos alertas, na ordem."""

    return [a.tipo for a in alertas]


def test_sem_nada_para_avisar(empresa, davi):
    assert AgendadorRotinas(empresa).executar(HOJE) == []


def test_atualizar_saldos_cria_os_periodos(empresa, antiga):
    antiga._ferias._periodos.clear()
    AgendadorRotinas(empresa).atualizar_saldos(HOJE)
    assert len(antiga._ferias.periodos()) == 2


def test_ferias_vencidas_num_alerta_so(empresa, antiga):
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    vencidas = [a for a in alertas if a.tipo is TipoAlerta.FERIAS_VENCIDAS]
    assert len(vencidas) == 1
    assert "30 dia(s) de 1 período(s)" in vencidas[0].mensagem
    assert vencidas[0].matricula == antiga.matricula


def test_ferias_a_vencer(empresa, antiga):
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    [a_vencer] = [a for a in alertas
                  if a.tipo is TipoAlerta.FERIAS_A_VENCER]
    prazo = antiga.periodos_aquisitivos()[1].limite_para_gozo()
    assert f"até {prazo:%d/%m/%Y}" in a_vencer.mensagem


def test_ferias_sem_decisao_so_as_proximas(empresa, antiga):
    agendador = AgendadorRotinas(empresa)
    antiga.solicitar_ferias(dia_que_pode_comecar(20), 15)
    assert TipoAlerta.FERIAS_SEM_DECISAO not in tipos(
        agendador.executar(HOJE))
    antiga.solicitar_ferias(dia_que_pode_comecar(2), 15)
    assert TipoAlerta.FERIAS_SEM_DECISAO in tipos(agendador.executar(HOJE))


def test_atestado_pendente(empresa, novata):
    novata.enviar_atestado(ONTEM, 1, "a.pdf")
    assert TipoAlerta.ATESTADO_PENDENTE in tipos(
        AgendadorRotinas(empresa).executar(HOJE))


def test_faltas_dos_ultimos_dias(empresa, novata):
    [alerta] = [a for a in AgendadorRotinas(empresa).executar(HOJE)
                if a.tipo is TipoAlerta.FALTAS]
    assert f"{len(novata.faltas())} falta(s)" in alerta.mensagem


def test_ponto_aberto_e_a_batida_do_rh(empresa, davi, novata):
    # Uma entrada num dia útil recente, sem a saída.
    dia = max(d for d in novata.faltas())
    novata.bater_ponto(datetime.combine(dia, time(8)).astimezone())
    agendador = AgendadorRotinas(empresa)
    assert TipoAlerta.PONTO_ABERTO in tipos(agendador.executar(HOJE))
    davi.lancar_batida(novata,
                       datetime.combine(dia, time(17)).astimezone())
    assert TipoAlerta.PONTO_ABERTO not in tipos(agendador.executar(HOJE))


def test_alertas_ordenados_pelo_tipo(empresa, antiga, novata):
    novata.enviar_atestado(ONTEM, 1, "a.pdf")
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    ordem = list(TipoAlerta)
    posicoes = [ordem.index(t) for t in tipos(alertas)]
    assert posicoes == sorted(posicoes)


def test_desligados_nao_geram_alertas(empresa, davi, antiga):
    davi.desligar(antiga, ONTEM)
    assert AgendadorRotinas(empresa).executar(HOJE) == []


def test_quem_ve_o_que(empresa, davi, antiga, novata):
    gerente = GerenteRH(empresa, "Carla Lima", "111.444.777-35", 99,
                        empresa.buscar_cargo("Analista"),
                        empresa.buscar_setor("RH"), Decimal("7000"))
    empresa.adicionar_funcionario(gerente)
    gestora = gerente.promover_a_gestor(antiga, empresa.buscar_setor("TI"))
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    de = AgendadorRotinas.visiveis_para
    assert de(davi, alertas) == alertas
    # A gestora vê os dela e os da equipe (a novata).
    assert {a.matricula for a in de(gestora, alertas)} == {
        gestora.matricula, novata.matricula}
    assert {a.matricula for a in de(novata, alertas)} == {novata.matricula}


def test_alerta_em_texto():
    alerta = Alerta(TipoAlerta.FALTAS, 3, "Bruno: 1 falta(s)")
    assert str(alerta) == "[Faltas sem justificativa] Bruno: 1 falta(s)"
