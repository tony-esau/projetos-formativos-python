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


def test_meta_atrasada(empresa, davi, antiga):
    gerente = GerenteRH(empresa, "Carla Lima", "111.444.777-35", 9,
                        empresa.buscar_cargo("Analista"),
                        empresa.buscar_setor("RH"), Decimal("7000"),
                        date(2020, 1, 6))
    empresa.adicionar_funcionario(gerente)
    gerente.definir_meta(antiga, "Entregar o painel", ONTEM,
                         HOJE - timedelta(days=30))
    gerente.definir_meta(antiga, "Outra, no prazo", HOJE,
                         HOJE - timedelta(days=30))
    metas = [a for a in AgendadorRotinas(empresa).executar(HOJE)
             if a.tipo is TipoAlerta.META_ATRASADA]
    assert len(metas) == 1
    assert "Entregar o painel" in metas[0].mensagem


@pytest.fixture
def carla(empresa):
    """Uma gerente de RH, para avaliar e definir metas."""

    carla = GerenteRH(empresa, "Carla Lima", "111.444.777-35", 9,
                      empresa.buscar_cargo("Analista"),
                      empresa.buscar_setor("RH"), Decimal("7000"),
                      date(2020, 1, 6))
    empresa.adicionar_funcionario(carla)
    return carla


def test_novidades_de_desempenho(empresa, davi, antiga, carla):
    carla.definir_meta(antiga, "Entregar o painel",
                       HOJE + timedelta(days=30), HOJE)
    carla.avaliar(antiga, 4, hoje=HOJE)
    meta = carla.definir_meta(antiga, "Outra", HOJE + timedelta(days=9),
                              HOJE - timedelta(days=3))
    carla.concluir_meta(antiga, meta, True, HOJE)
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    novidades = [a for a in alertas if a.tipo in (
        TipoAlerta.NOVA_META, TipoAlerta.META_CONCLUIDA,
        TipoAlerta.NOVA_AVALIACAO)]
    assert tipos(novidades) == [TipoAlerta.NOVA_META,
                                TipoAlerta.META_CONCLUIDA,
                                TipoAlerta.NOVA_AVALIACAO]
    assert "Carla Lima definiu a meta" in novidades[0].mensagem
    assert "concluída como atingida" in novidades[1].mensagem
    assert "nota 4" in novidades[2].mensagem


def test_novidade_some_depois_de_uma_semana(empresa, davi, antiga, carla):
    carla.avaliar(antiga, 3, hoje=HOJE - timedelta(days=8))
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    assert TipoAlerta.NOVA_AVALIACAO not in tipos(alertas)


def test_novidade_so_para_a_propria_pessoa(empresa, davi, antiga, carla):
    carla.avaliar(antiga, 4, hoje=HOJE)
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    ve = AgendadorRotinas.visiveis_para
    assert TipoAlerta.NOVA_AVALIACAO in tipos(ve(antiga, alertas))
    # Nem o RH vê a novidade dos outros: ela não é uma pendência.
    assert TipoAlerta.NOVA_AVALIACAO not in tipos(ve(davi, alertas))
    assert TipoAlerta.NOVA_AVALIACAO not in tipos(ve(carla, alertas))


def test_vaga_pedida_espera_o_rh(empresa, davi, antiga, carla):
    gestora = carla.promover_a_gestor(antiga, empresa.buscar_setor("TI"))
    vaga = gestora.solicitar_vaga(empresa, empresa.buscar_cargo("Analista"),
                                  "Ajudar no suporte", hoje=HOJE)
    ve = AgendadorRotinas.visiveis_para
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    assert TipoAlerta.VAGA_SOLICITADA in tipos(ve(davi, alertas))
    assert TipoAlerta.VAGA_SOLICITADA in tipos(ve(gestora, alertas))
    davi.abrir_vaga(vaga, HOJE)
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    assert TipoAlerta.VAGA_SOLICITADA not in tipos(alertas)


def test_novidade_da_candidatura(empresa, davi, antiga):
    from rh.recrutamento.candidatura import EtapaSeletiva
    vaga = davi.criar_vaga(empresa.buscar_cargo("Analista"),
                           empresa.buscar_setor("RH"), "Apoio", hoje=HOJE)
    c = antiga.candidatar(vaga, HOJE)
    alertas = AgendadorRotinas(empresa).executar(HOJE)
    # Inscrever-se não é novidade: a pessoa mesma fez.
    assert TipoAlerta.CANDIDATURA not in tipos(alertas)
    davi.mover_candidatura(c, EtapaSeletiva.TRIAGEM, "Currículo ok", HOJE)
    ve = AgendadorRotinas.visiveis_para
    [alerta] = [a for a in ve(antiga, AgendadorRotinas(empresa).executar(
        HOJE)) if a.tipo is TipoAlerta.CANDIDATURA]
    assert "está em triagem (Currículo ok)" in alerta.mensagem
