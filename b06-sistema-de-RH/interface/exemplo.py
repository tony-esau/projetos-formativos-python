"""Uma empresa de exemplo, para testar o sistema sem digitar tudo.

Os nomes são inventados, e os CPFs foram gerados só para passar na
validação: não são de ninguém.
"""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from rh.beneficios.beneficio import BeneficioFixo, ValeTransporte
from rh.folha.competencia import Competencia
from rh.folha.vinculo import VinculoPJ
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH
from rh.recrutamento.candidatura import EtapaSeletiva
from rh.solicitacao import StatusSolicitacao


def empresa_de_exemplo() -> Empresa:
    """Monta uma empresa com setores, cargos e oito pessoas.

    Matrícula 1: gerente de RH. Matrícula 2: analista de RH.
    Matrícula 4: gestora do setor de TI. As outras são funcionários.
    Há pedidos de férias pendentes para a gestora e para a gerente.
    """

    empresa = Empresa("Cariri Tecnologia Ltda")
    for nome in ("RH", "Financeiro", "TI", "Vendas"):
        empresa.adicionar_setor(Setor(nome))

    # A gerente é cadastrada direto: alguém precisa existir para
    # admitir os outros. Depois, todos entram pelas mãos do RH.
    rh = empresa.buscar_setor("RH")
    gerente = GerenteRH(empresa, "Carla Lima", "526.018.159-06", 1,
                        _cargo(empresa, "Gerente de RH", 7000, 12000), rh,
                        Decimal("9500"), date(2019, 2, 4),
                        email="carla.lima@cariritec.com.br")
    empresa.adicionar_funcionario(gerente)
    analista = AnalistaRH(empresa, "Davi Melo", "083.016.613-05", 2,
                          _cargo(empresa, "Analista de RH", 3000, 6000),
                          rh, Decimal("4200"), date(2021, 7, 12),
                          telefone="(88) 99812-3456")
    empresa.adicionar_funcionario(analista)

    analista_fin = gerente.cadastrar_cargo("Analista financeiro", 3000,
                                           5500)
    dev = gerente.cadastrar_cargo("Desenvolvedor", 4000, 9000)
    vendedor = gerente.cadastrar_cargo("Vendedor", 1800, 3500)
    gerente.cadastrar_cargo("Coordenador", 6000, 10000)

    bruno = analista.admitir("Bruno Reis", "186.091.390-34", analista_fin,
                     empresa.buscar_setor("Financeiro"), Decimal("4100"),
                     date(2022, 3, 1), email="bruno.reis@cariritec.com.br")
    ana = analista.admitir("Ana Souza", "996.030.824-30", dev,
                           empresa.buscar_setor("TI"), Decimal("7800"),
                           date(2020, 9, 14))
    elias = analista.admitir("Elias Nunes", "628.194.821-12", dev,
                     empresa.buscar_setor("TI"), Decimal("5200"),
                     date(2023, 1, 9))
    fernanda = analista.admitir("Fernanda Alves", "993.518.190-19", vendedor,
                     empresa.buscar_setor("Vendas"), Decimal("2600"),
                     date(2024, 5, 20))
    gustavo = analista.admitir("Gustavo Prado", "937.865.797-41",
                               vendedor, empresa.buscar_setor("Vendas"),
                               Decimal("2200"), date(2022, 11, 3))
    helena = analista.admitir("Helena Rocha", "543.231.948-97", dev,
                     empresa.buscar_setor("TI"), Decimal("4500"),
                     date(2025, 2, 17))

    # O Elias passou a prestar serviço como PJ.
    analista.alterar_vinculo(elias, VinculoPJ())
    _ferias_anteriores(empresa, gerente.matricula)
    ana = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    analista.reajustar_salario(gustavo, Decimal("2450"))
    analista.desligar(gustavo, date(2026, 6, 30))

    # Pedidos de férias, com datas a partir de hoje para serem válidos:
    # o do Elias espera a gestora Ana; os do Bruno e da Fernanda, que
    # estão em setores sem gestor, esperam a gerente de RH.
    inicio = _segunda_depois(date.today() + timedelta(days=30))
    elias.solicitar_ferias(inicio, 20)
    bruno.solicitar_ferias(inicio + timedelta(days=7), 15)
    pedido = fernanda.solicitar_ferias(inicio + timedelta(days=28), 30)
    gerente.aprovar_ferias(fernanda, pedido)

    _simular_ponto(empresa)
    # O Elias faltou na primeira quarta-feira, e a Ana justificou.
    quarta = _quarta_da_primeira_semana()
    ana.justificar_falta(elias, quarta, "Consulta médica com declaração")
    # A Helena faltou na segunda da segunda semana e mandou um atestado,
    # que espera o RH.
    helena.enviar_atestado(_segunda_da_segunda_semana(), 1,
                           "atestado_helena.pdf")
    # A Helena declarou um dependente para o IRRF.
    analista.definir_dependentes(helena, 1)

    # Benefícios: vale-transporte para quem pediu, e plano de saúde com
    # coparticipação para quatro pessoas.
    analista.conceder_beneficio(bruno, ValeTransporte(Decimal("12"), 22))
    analista.conceder_beneficio(fernanda, ValeTransporte(Decimal("9"), 22))
    for pessoa in (gerente, analista, ana, helena):
        analista.conceder_beneficio(pessoa, BeneficioFixo(
            "Plano de saúde", Decimal("450"), Decimal("80")))

    # A folha do mês passado: gerada pelo Davi, aprovada pela Carla e
    # paga. Assim, todos já têm um holerite para ver.
    mes_passado = Competencia.de_data(date.today().replace(day=1)
                                      - timedelta(days=1))
    analista.gerar_folha(mes_passado)
    gerente.aprovar_folha(mes_passado)
    analista.marcar_folha_como_paga(mes_passado)

    # Um pedido de reajuste da Helena, esperando a gerente.
    analista.solicitar_reajuste(helena, Decimal("5000"),
                                "Entregas acima do esperado no semestre")

    _desempenho(gerente, analista, ana, bruno, elias, fernanda, helena)
    _recrutamento(empresa, analista, ana, fernanda)
    return empresa


def _recrutamento(empresa: Empresa, analista: AnalistaRH, ana, fernanda):
    """Três vagas em momentos diferentes da seleção.

    1. Desenvolvedor no TI, pedida pela Ana e aberta pelo Davi, com três
       candidatos de fora: um na entrevista, uma na triagem e um
       reprovado.
    2. Coordenador em Vendas, interna, com a Fernanda concorrendo.
    3. Outra vaga pedida pela Ana, esperando o RH abrir (gera aviso).
    """

    hoje = date.today()

    def dia(dias_atras: int) -> date:
        """A data de alguns dias atrás."""

        return hoje - timedelta(days=dias_atras)

    dev = empresa.buscar_cargo("Desenvolvedor")
    vaga = ana.solicitar_vaga(empresa, dev, "Desenvolver e manter as APIs "
                              "de pagamento em Python", hoje=dia(20))
    analista.abrir_vaga(vaga, dia(18))
    joao = analista.cadastrar_candidato("João Pedro Alves",
                                        "418.273.650-80",
                                        "joao.alves@email.com", hoje=dia(17))
    marina = analista.cadastrar_candidato("Marina Costa", "305.918.264-70",
                                          telefone="(88) 99876-5432",
                                          hoje=dia(16))
    rafael = analista.cadastrar_candidato("Rafael Moura", "872.146.395-64",
                                          "rafael.moura@email.com",
                                          hoje=dia(16))
    e = EtapaSeletiva
    c = analista.inscrever(joao, vaga, dia(17))
    analista.mover_candidatura(c, e.TRIAGEM, hoje=dia(15))
    analista.mover_candidatura(c, e.ENTREVISTA, "Entrevista com a Ana",
                               dia(8))
    c = analista.inscrever(marina, vaga, dia(16))
    analista.mover_candidatura(c, e.TRIAGEM, hoje=dia(3))
    c = analista.inscrever(rafael, vaga, dia(16))
    analista.mover_candidatura(c, e.REPROVADA,
                               "Ainda sem experiência com Python", dia(14))

    interna = analista.criar_vaga(
        empresa.buscar_cargo("Coordenador"), empresa.buscar_setor("Vendas"),
        "Coordenar a equipe de vendas e as metas do trimestre", True,
        dia(10))
    c = fernanda.candidatar(interna, dia(6))
    analista.mover_candidatura(c, e.TRIAGEM, "Currículo aprovado", dia(1))

    ana.solicitar_vaga(empresa, dev, "Cuidar dos testes automatizados",
                       hoje=dia(2))


def _desempenho(gerente: GerenteRH, analista: AnalistaRH, ana, bruno,
                elias, fernanda, helena):
    """Avaliações do ano passado e deste, metas e treinamentos.

    A Ana avalia a equipe de TI; a Carla avalia quem está em setor sem
    gestor (Bruno e Fernanda) e os gestores (a Ana) e quem é do RH.
    """

    hoje = date.today()
    ano_passado = date(hoje.year - 1, 12, 10)
    ana.avaliar(elias, 4, "Boas entregas na API", ano_passado)
    ana.avaliar(helena, 3, hoje=ano_passado)
    gerente.avaliar(bruno, 5, "Fechou o ano sem nenhuma pendência",
                    ano_passado)
    gerente.avaliar(fernanda, 3, hoje=ano_passado)
    gerente.avaliar(ana, 4, "Montou a equipe de TI", ano_passado)
    gerente.avaliar(analista, 4, hoje=ano_passado)
    # Neste ano, só o Elias já foi avaliado: os outros estão pendentes.
    ana.avaliar(elias, 4, hoje=hoje)

    # Metas: uma em andamento, uma atrasada (gera aviso) e uma atingida.
    ana.definir_meta(helena, "Migrar os relatórios para o novo banco",
                     hoje + timedelta(days=90), hoje - timedelta(days=2))
    ana.definir_meta(elias, "Documentar a API de pagamentos",
                     hoje - timedelta(days=5), hoje - timedelta(days=60))
    meta = gerente.definir_meta(bruno, "Fechar a conciliação até o dia 5",
                                hoje - timedelta(days=60),
                                hoje - timedelta(days=120))
    gerente.concluir_meta(bruno, meta, True, hoje - timedelta(days=58))

    analista.registrar_treinamento(helena, "Python para análise de dados",
                                   40, hoje - timedelta(days=45))
    analista.registrar_treinamento(analista, "LGPD para o RH", 8,
                                   hoje - timedelta(days=100))
    analista.registrar_treinamento(fernanda, "Técnicas de negociação", 16,
                                   hoje - timedelta(days=20))


def _segunda_da_segunda_semana() -> date:
    """A segunda-feira da segunda semana simulada."""

    return _segunda_tres_semanas_atras() + timedelta(weeks=1)


def _ferias_anteriores(empresa: Empresa, aprovador: int):
    """Dá a cada ativo as férias dos anos antes do sistema existir.

    Cada período, menos o mais recente, ganha 30 dias de férias já
    tiradas, como se viessem de um arquivo antigo. O Bruno fica também
    com o penúltimo período em aberto, para o exemplo ter férias
    vencidas. Sem isso, quem foi admitido anos atrás teria todos os
    períodos vencidos, o que não acontece numa empresa de verdade.
    """

    for funcionario in empresa.funcionarios_ativos():
        abertos = 2 if funcionario.nome == "Bruno Reis" else 1
        periodos = funcionario.periodos_aquisitivos()
        for periodo in periodos[:len(periodos) - abertos]:
            inicio = _segunda_depois(periodo.fim + timedelta(days=60))
            ferias = funcionario._ferias._restaurar(
                periodo.inicio, inicio, 30, inicio - timedelta(days=45))
            ferias._restaurar_status(StatusSolicitacao.APROVADA, None,
                                     aprovador, None)


def _segunda_tres_semanas_atras() -> date:
    """O começo do ponto simulado: a segunda-feira de 3 semanas atrás."""

    dia = date.today() - timedelta(weeks=3)
    return dia - timedelta(days=dia.weekday())


def _quarta_da_primeira_semana() -> date:
    """A quarta-feira da primeira semana simulada."""

    return _segunda_tres_semanas_atras() + timedelta(days=2)


def _simular_ponto(empresa: Empresa):
    """Cria 3 semanas de batidas de ponto, até ontem, para cada ativo.

    Todos fazem das 8h às 12h e das 13h às 17h, com quatro exceções: a
    Helena fica até as 18h às terças, o Bruno sai às 16h30 às sextas, o
    Elias falta na primeira quarta-feira e a Helena, na segunda segunda.
    """

    inicio = _segunda_tres_semanas_atras()
    ontem = date.today() - timedelta(days=1)
    for funcionario in empresa.funcionarios_ativos():
        # Em vez de esperar semanas de uso, o controle de ponto do
        # exemplo começa 3 semanas atrás, como se viesse de um arquivo.
        funcionario._ponto._restaurar(inicio, [], {})
        dia = inicio
        while dia <= ontem:
            if dia.weekday() < 5 and not _faltou(funcionario.nome, dia):
                for hora in _horarios(funcionario.nome, dia):
                    funcionario.bater_ponto(
                        datetime.combine(dia, hora).astimezone())
            dia += timedelta(days=1)


def _faltou(nome: str, dia: date) -> bool:
    """As duas faltas simuladas: Elias e Helena."""

    return ((nome == "Elias Nunes" and dia == _quarta_da_primeira_semana())
            or (nome == "Helena Rocha"
                and dia == _segunda_da_segunda_semana()))


def _horarios(nome: str, dia: date) -> list[time]:
    """As quatro batidas de um dia: entrada, almoço, volta e saída."""

    saida = time(17)
    if nome == "Helena Rocha" and dia.weekday() == 1:
        saida = time(18)
    elif nome == "Bruno Reis" and dia.weekday() == 4:
        saida = time(16, 30)
    return [time(8), time(12), time(13), saida]


def _segunda_depois(dia: date) -> date:
    """A primeira segunda-feira a partir do dia (o próprio, se for)."""

    # weekday(): segunda é 0. (7 - 0) % 7 = 0, então segunda fica igual.
    return dia + timedelta(days=(7 - dia.weekday()) % 7)


def _cargo(empresa: Empresa, nome: str, minimo: int,
           maximo: int) -> Cargo:
    """Cria e cadastra um cargo antes de existir alguém do RH."""

    cargo = Cargo(nome, Decimal(minimo), Decimal(maximo))
    empresa.adicionar_cargo(cargo)
    return cargo
