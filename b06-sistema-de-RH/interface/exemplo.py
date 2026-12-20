"""Uma empresa de exemplo, para testar o sistema sem digitar tudo.

Os nomes são inventados, e os CPFs foram gerados só para passar na
validação: não são de ninguém.
"""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from rh.beneficios.beneficio import BeneficioFixo, ValeTransporte
from rh.folha.competencia import Competencia
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.rescisao import MotivoRescisao
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VinculoEstagio, VinculoPJ
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH
from rh.ponto.afastamento import TipoAfastamento
from rh.recrutamento.candidatura import EtapaSeletiva
from rh.solicitacao import StatusSolicitacao
from rh.texto import normalizar


def empresa_de_exemplo(completa: bool = True) -> Empresa:
    """Monta uma empresa de exemplo, já com meses de uso.

    As oito primeiras matrículas são sempre as mesmas. Matrícula 1:
    gerente de RH. Matrícula 2: analista de RH. Matrícula 4: gestora
    do setor de TI. As outras são funcionários. Há pedidos de férias
    pendentes para a gestora e para a gerente.

    Com completa=True (o padrão), a empresa ganha mais dois setores e
    cerca de vinte pessoas, e as folhas do ano inteiro: é a versão que
    o programa usa, com dados para os relatórios. Com completa=False,
    ficam só as oito primeiras pessoas e a folha do mês passado; os
    testes usam essa versão, porque os valores dela não mudam.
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
                             empresa.buscar_setor("Financeiro"),
                             Decimal("4100"), date(2022, 3, 1),
                             email="bruno.reis@cariritec.com.br")
    ana = analista.admitir("Ana Souza", "996.030.824-30", dev,
                           empresa.buscar_setor("TI"), Decimal("7800"),
                           date(2020, 9, 14))
    elias = analista.admitir("Elias Nunes", "628.194.821-12", dev,
                             empresa.buscar_setor("TI"), Decimal("5200"),
                             date(2023, 1, 9))
    fernanda = analista.admitir("Fernanda Alves", "993.518.190-19",
                                vendedor, empresa.buscar_setor("Vendas"),
                                Decimal("2600"), date(2024, 5, 20))
    gustavo = analista.admitir("Gustavo Prado", "937.865.797-41",
                               vendedor, empresa.buscar_setor("Vendas"),
                               Decimal("2200"), date(2022, 11, 3))
    helena = analista.admitir("Helena Rocha", "543.231.948-97", dev,
                              empresa.buscar_setor("TI"), Decimal("4500"),
                              date(2025, 2, 17))
    if completa:
        _admitir_mais(empresa, gerente, analista)

    # O Elias passou a prestar serviço como PJ.
    analista.alterar_vinculo(elias, VinculoPJ())
    # O Gustavo sai antes de as férias antigas serem lançadas: assim,
    # ele não ganha férias de depois do desligamento.
    analista.reajustar_salario(gustavo, Decimal("2450"))
    analista.desligar(gustavo, date(2026, 6, 30))
    _ferias_anteriores(empresa, gerente.matricula)
    ana = gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))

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
    mes = _mes_da_folha_de_exemplo()
    if completa:
        _folhas_anteriores(gerente, analista, mes)
    analista.gerar_folha(mes)
    gerente.aprovar_folha(mes)
    analista.marcar_folha_como_paga(mes)
    # De novembro em diante, a 1ª parcela do 13º já saiu também.
    if mes.mes >= 11:
        analista.gerar_decimo_terceiro(mes.ano, 1)
        gerente.aprovar_folha(Competencia(mes.ano, 11),
                              TipoFolha.DECIMO_TERCEIRO_1)
        analista.marcar_folha_como_paga(Competencia(mes.ano, 11),
                                        TipoFolha.DECIMO_TERCEIRO_1)
    # A Helena tem horas a mais no banco; metade vai ser paga neste
    # mês, arredondada para baixo em meias horas. O saldo muda com o
    # dia de hoje, por isso a conta.
    meias_horas = int(helena.saldo_banco_de_horas() /
                      timedelta(minutes=30)) // 2
    if meias_horas > 0:
        analista.pagar_horas_extras(helena,
                                    timedelta(minutes=30 * meias_horas))

    # Um pedido de reajuste da Helena, esperando a gerente.
    analista.solicitar_reajuste(helena, Decimal("5000"),
                                "Entregas acima do esperado no semestre")

    _desempenho(gerente, analista, ana, bruno, elias, fernanda, helena)
    _recrutamento(empresa, analista, ana, fernanda)
    if completa:
        _movimentar_mais(empresa, gerente, analista)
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


# ---------------- a empresa completa ----------------
# Cada linha: nome, CPF, cargo, setor, salário, admissão e vínculo
# (None é CLT). Quem tem data de saída é desligado nela.
MAIS_PESSOAS = [
    ("Igor Batista", "158.813.998-03", "Contador", "Financeiro", 6800,
     date(2018, 8, 6), None),
    ("Juliana Freitas", "698.797.309-17", "Assistente administrativo",
     "Financeiro", 2300, date(2023, 4, 3), None),
    ("Kátia Moreira", "114.170.753-50", "Analista financeiro",
     "Financeiro", 3900, date(2026, 3, 2), None),
    ("Lucas Pereira", "645.568.151-77", "Desenvolvedor", "TI", 6200,
     date(2021, 5, 17), None),
    ("Mariana Duarte", "884.472.940-72", "Analista de dados", "TI", 5600,
     date(2022, 8, 22), None),
    ("Nicolas Ferraz", "557.616.987-57", "Estagiário", "TI", 1400,
     date(2026, 2, 2), VinculoEstagio),
    ("Otávio Lins", "168.976.846-00", "Desenvolvedor", "TI", 8200,
     date(2024, 1, 15), VinculoPJ),
    ("Paula Teixeira", "978.809.320-54", "Vendedor", "Vendas", 2900,
     date(2021, 10, 4), None),
    ("Renato Cruz", "819.672.731-38", "Vendedor", "Vendas", 2400,
     date(2025, 6, 9), None),
    ("Sabrina Lopes", "778.486.488-42", "Vendedor", "Vendas", 2100,
     date(2026, 5, 4), None),
    ("Tiago Barros", "766.344.002-10", "Vendedor", "Vendas", 2300,
     date(2023, 2, 13), None),
    ("Vanessa Queiroz", "978.753.477-18", "Analista de marketing",
     "Marketing", 5400, date(2020, 11, 9), None),
    ("Wesley Campos", "876.804.571-90", "Designer", "Marketing", 4300,
     date(2022, 3, 21), None),
    ("Yasmin Ribeiro", "784.726.714-45", "Analista de marketing",
     "Marketing", 3600, date(2025, 9, 1), None),
    ("Bianca Sales", "751.362.701-01", "Estagiário", "Marketing", 1300,
     date(2026, 7, 1), VinculoEstagio),
    ("Caio Nogueira", "079.819.331-02", "Técnico de suporte", "Suporte",
     3500, date(2019, 6, 10), None),
    ("Daniela Pires", "908.452.059-94", "Técnico de suporte", "Suporte",
     2600, date(2022, 1, 24), None),
    ("Eduardo Matos", "972.837.929-37", "Técnico de suporte", "Suporte",
     2400, date(2024, 9, 16), None),
    ("Flávia Andrade", "841.622.948-10", "Técnico de suporte", "Suporte",
     2300, date(2025, 11, 10), None),
    ("Hugo Siqueira", "662.836.016-42", "Técnico de suporte", "Suporte",
     2200, date(2023, 7, 3), None),
    ("Isabela Torres", "105.500.875-67", "Assistente administrativo",
     "RH", 2500, date(2024, 2, 5), None),
]

# Quem saiu da empresa neste ano: quando, por quê e se o aviso prévio
# foi indenizado. Os dois saem com o cálculo da rescisão.
DESLIGAMENTOS = {
    "Tiago Barros": (date(2026, 8, 31), MotivoRescisao.SEM_JUSTA_CAUSA,
                     True),
    "Hugo Siqueira": (date(2026, 4, 30), MotivoRescisao.PEDIDO_DE_DEMISSAO,
                      False),
}


def _admitir_mais(empresa: Empresa, gerente: GerenteRH,
                  analista: AnalistaRH):
    """Mais setores, cargos e pessoas, com dois novos gestores.

    Também contrata uma pessoa pelo recrutamento, para o funil ter uma
    vaga preenchida do começo ao fim.
    """

    for nome in ("Marketing", "Suporte"):
        analista.cadastrar_setor(nome)
    for nome, minimo, maximo in (
            ("Contador", 5000, 9000),
            ("Assistente administrativo", 1800, 3000),
            ("Analista de dados", 4000, 8000),
            ("Estagiário", 1000, 1600),
            ("Analista de marketing", 3000, 6500),
            ("Designer", 3200, 7000),
            ("Técnico de suporte", 2000, 3800)):
        gerente.cadastrar_cargo(nome, minimo, maximo)

    for nome, cpf, cargo, setor, salario, admissao, vinculo in \
            MAIS_PESSOAS:
        email = (_email(nome) if vinculo is not VinculoEstagio else None)
        analista.admitir(nome, cpf, empresa.buscar_cargo(cargo),
                         empresa.buscar_setor(setor), Decimal(salario),
                         admissao, email=email,
                         vinculo=vinculo() if vinculo else None)
    for nome, (data, motivo, indenizado) in DESLIGAMENTOS.items():
        pessoa = _pessoa(empresa, nome)
        # As férias de antes da saída já tinham sido tiradas; a
        # rescisão paga só as do último período.
        _ferias_tiradas(pessoa, gerente.matricula, data)
        analista.rescindir(pessoa, data, motivo, indenizado,
                           datetime.combine(data, time(17)))

    gerente.promover_a_gestor(_pessoa(empresa, "Vanessa Queiroz"),
                              empresa.buscar_setor("Marketing"))
    caio = gerente.promover_a_gestor(_pessoa(empresa, "Caio Nogueira"),
                                     empresa.buscar_setor("Suporte"))

    # Dependentes para o IRRF e benefícios para quase todos.
    analista.definir_dependentes(_pessoa(empresa, "Igor Batista"), 2)
    analista.definir_dependentes(_pessoa(empresa, "Caio Nogueira"), 1)
    analista.definir_dependentes(_pessoa(empresa, "Paula Teixeira"), 1)
    for pessoa in empresa.funcionarios_ativos():
        if pessoa.matricula <= 8 or pessoa.vinculo.tipo() != "CLT":
            continue
        if pessoa.salario < 3000:
            analista.conceder_beneficio(
                pessoa, ValeTransporte(Decimal("9"), 22))
        analista.conceder_beneficio(pessoa, BeneficioFixo(
            "Plano de saúde", Decimal("450"), Decimal("80")))
    for pessoa in empresa.funcionarios_ativos():
        if pessoa.vinculo.tipo() == "CLT" and pessoa.salario >= 3500:
            analista.conceder_beneficio(pessoa, BeneficioFixo(
                "Vale-alimentação", Decimal("600"), Decimal("0")))

    _contratacao_pelo_recrutamento(empresa, analista, caio)


def _contratacao_pelo_recrutamento(empresa: Empresa, analista: AnalistaRH,
                                   caio):
    """Uma vaga de suporte pedida pelo Caio e preenchida há 40 dias."""

    hoje = date.today()

    def dia(dias_atras: int) -> date:
        """A data de alguns dias atrás."""

        return hoje - timedelta(days=dias_atras)

    vaga = caio.solicitar_vaga(
        empresa, empresa.buscar_cargo("Técnico de suporte"),
        "Atender os chamados dos clientes no turno da manhã", hoje=dia(80))
    analista.abrir_vaga(vaga, dia(78))
    e = EtapaSeletiva
    candidatos = [
        ("Gabriel Lima", "475.177.992-31", e.APROVADA),
        ("Larissa Souto", "298.369.579-44", e.REPROVADA),
        ("Mateus Rocha", "318.603.208-30", e.REPROVADA),
        ("Natália Viana", "073.702.838-60", e.TRIAGEM),
        ("Pedro Henrique Sá", "222.646.861-70", e.INSCRITA),
    ]
    escolhida = None
    for nome, cpf, ate in candidatos:
        candidato = analista.cadastrar_candidato(nome, cpf, _email(nome),
                                                 hoje=dia(76))
        c = analista.inscrever(candidato, vaga, dia(75))
        if ate is e.INSCRITA:
            continue
        analista.mover_candidatura(c, e.TRIAGEM, hoje=dia(70))
        if ate is e.TRIAGEM:
            continue
        analista.mover_candidatura(c, e.ENTREVISTA, "Entrevista com o Caio",
                                   dia(60))
        motivo = ("Perfil aprovado pelo gestor" if ate is e.APROVADA
                  else "Outro candidato com mais experiência")
        analista.mover_candidatura(c, ate, motivo, dia(50))
        if ate is e.APROVADA:
            escolhida = c
    analista.contratar(escolhida, Decimal("2300"), dia(40))


def _folhas_anteriores(gerente: GerenteRH, analista: AnalistaRH,
                       mes: Competencia):
    """As folhas de janeiro até o mês antes de mes, todas pagas.

    Assim, os relatórios de custo e o histórico de holerites já têm o
    ano inteiro para mostrar.
    """

    for numero in range(1, mes.mes):
        competencia = Competencia(mes.ano, numero)
        analista.gerar_folha(competencia)
        gerente.aprovar_folha(competencia)
        analista.marcar_folha_como_paga(competencia)


def _movimentar_mais(empresa: Empresa, gerente: GerenteRH,
                     analista: AnalistaRH):
    """Avaliações, metas, treinamentos, férias, reajustes, afastamentos
    e mais vagas para as pessoas da empresa completa.
    """

    hoje = date.today()
    ano_passado = date(hoje.year - 1, 12, 10)

    def pessoa(nome: str):
        """O funcionário com esse nome."""

        return _pessoa(empresa, nome)

    def lider_de(funcionario):
        """Quem avalia: o gestor do setor. A gerente avalia os gestores
        e quem está em setor sem gestor.
        """

        gestor = funcionario.setor.gestor
        if gestor is None or gestor.matricula == funcionario.matricula:
            return gerente
        return gestor

    # Avaliações do ano passado, para quem já tinha passado da
    # experiência (90 dias) em dezembro.
    notas = {"Igor Batista": 5, "Juliana Freitas": 3, "Lucas Pereira": 5,
             "Mariana Duarte": 4, "Paula Teixeira": 4, "Renato Cruz": 2,
             "Vanessa Queiroz": 5, "Wesley Campos": 4, "Yasmin Ribeiro": 3,
             "Caio Nogueira": 4, "Daniela Pires": 3, "Eduardo Matos": 3,
             "Flávia Andrade": 3, "Isabela Torres": 4}
    comentarios = {
        "Igor Batista": "Fechou todos os balanços no prazo",
        "Lucas Pereira": "Referência técnica da equipe",
        "Renato Cruz": "Precisa melhorar o acompanhamento dos clientes",
        "Vanessa Queiroz": "Liderou a campanha de lançamento",
    }
    for nome, nota in notas.items():
        funcionario = pessoa(nome)
        if funcionario.data_admissao <= ano_passado - timedelta(days=90):
            lider_de(funcionario).avaliar(funcionario, nota,
                                          comentarios.get(nome, ""),
                                          ano_passado)
    # Neste ano, parte já foi avaliada; o resto fica pendente.
    for nome, nota, comentario in (
            ("Lucas Pereira", 5, "Entregou a migração para a nuvem"),
            ("Mariana Duarte", 4, ""), ("Wesley Campos", 4, ""),
            ("Daniela Pires", 3, ""),
            ("Paula Teixeira", 5, "Maior volume de vendas do ano"),
            ("Igor Batista", 4, "")):
        funcionario = pessoa(nome)
        lider_de(funcionario).avaliar(funcionario, nota, comentario, hoje)

    # Metas em andamento, atrasadas, atingidas e não atingidas.
    metas = [
        ("Paula Teixeira", "Fechar 40 contratos no trimestre", 45, 40,
         None),
        ("Renato Cruz", "Retomar contato com a carteira inativa", -10, 70,
         None),
        ("Mariana Duarte", "Montar o painel de indicadores de vendas", 60,
         15, None),
        ("Lucas Pereira", "Migrar o sistema de pagamentos para a nuvem",
         -30, 150, True),
        ("Wesley Campos", "Refazer a identidade visual do site", -20, 110,
         True),
        ("Yasmin Ribeiro", "Dobrar os seguidores no Instagram", -15, 120,
         False),
        ("Daniela Pires", "Responder os chamados em até 4 horas", -3, 50,
         None),
        ("Eduardo Matos", "Criar a base de respostas do suporte", 30, 20,
         None),
        ("Igor Batista", "Preparar a declaração anual da empresa", 75, 10,
         None),
    ]
    for nome, descricao, prazo, desde, atingida in metas:
        funcionario = pessoa(nome)
        lider = lider_de(funcionario)
        meta = lider.definir_meta(funcionario, descricao,
                                  hoje + timedelta(days=prazo),
                                  hoje - timedelta(days=desde))
        if atingida is not None:
            lider.concluir_meta(funcionario, meta, atingida,
                                hoje + timedelta(days=prazo - 2))

    treinamentos = [
        ("Lucas Pereira", "Arquitetura em nuvem", 40, 200),
        ("Mariana Duarte", "Power BI avançado", 24, 150),
        ("Mariana Duarte", "SQL para análise de dados", 16, 60),
        ("Nicolas Ferraz", "Git e GitHub", 8, 120),
        ("Paula Teixeira", "Técnicas de negociação", 16, 20),
        ("Renato Cruz", "Técnicas de negociação", 16, 20),
        ("Sabrina Lopes", "Atendimento ao cliente", 12, 90),
        ("Wesley Campos", "Design de interfaces", 30, 180),
        ("Yasmin Ribeiro", "Marketing digital", 20, 75),
        ("Caio Nogueira", "Liderança de equipes", 24, 130),
        ("Daniela Pires", "Atendimento ao cliente", 12, 90),
        ("Eduardo Matos", "Atendimento ao cliente", 12, 90),
        ("Flávia Andrade", "Atendimento ao cliente", 12, 90),
        ("Isabela Torres", "LGPD para o RH", 8, 100),
        ("Igor Batista", "Reforma tributária", 20, 40),
    ]
    for nome, curso, horas, dias_atras in treinamentos:
        analista.registrar_treinamento(pessoa(nome), curso, horas,
                                       hoje - timedelta(days=dias_atras))

    # Férias: duas esperando o gestor e uma já aprovada.
    inicio = _segunda_depois(hoje + timedelta(days=40))
    pessoa("Lucas Pereira").solicitar_ferias(inicio, 15)
    pessoa("Wesley Campos").solicitar_ferias(inicio + timedelta(days=14),
                                             20)
    paula = pessoa("Paula Teixeira")
    pedido = paula.solicitar_ferias(inicio + timedelta(days=21), 30)
    gerente.aprovar_ferias(paula, pedido)

    # Reajustes: um aprovado e um esperando a gerente.
    pedido = analista.solicitar_reajuste(
        pessoa("Mariana Duarte"), Decimal("6200"),
        "Assumiu os relatórios de vendas", hoje=hoje - timedelta(days=30))
    gerente.aprovar_reajuste(pedido)
    analista.solicitar_reajuste(pessoa("Daniela Pires"), Decimal("2900"),
                                "Dois anos sem reajuste")

    # Afastamentos já encerrados e o atestado do Eduardo, aceito.
    analista.registrar_afastamento(
        pessoa("Renato Cruz"), TipoAfastamento.PATERNIDADE,
        hoje - timedelta(days=100), hoje - timedelta(days=81))
    analista.registrar_afastamento(
        pessoa("Daniela Pires"), TipoAfastamento.DOENCA,
        hoje - timedelta(days=160), hoje - timedelta(days=156))
    eduardo = pessoa("Eduardo Matos")
    falta = _quarta_da_primeira_semana() - timedelta(days=1)
    atestado = eduardo.enviar_atestado(falta, 1, "atestado_eduardo.pdf",
                                       falta + timedelta(days=1))
    analista.validar_atestado(eduardo, atestado)

    _mais_vagas(empresa, analista, pessoa("Vanessa Queiroz"))


def _mais_vagas(empresa: Empresa, analista: AnalistaRH, vanessa):
    """Uma vaga de marketing em seleção e uma de vendas cancelada."""

    hoje = date.today()

    def dia(dias_atras: int) -> date:
        """A data de alguns dias atrás."""

        return hoje - timedelta(days=dias_atras)

    vaga = vanessa.solicitar_vaga(
        empresa, empresa.buscar_cargo("Analista de marketing"),
        "Cuidar das redes sociais e das campanhas pagas", hoje=dia(30))
    analista.abrir_vaga(vaga, dia(28))
    e = EtapaSeletiva
    for nome, cpf, ate in (
            ("Renata Gomes", "642.524.776-20", e.APROVADA),
            ("Sérgio Antunes", "472.587.718-24", e.ENTREVISTA),
            ("Talita Brandão", "841.330.175-01", e.TRIAGEM),
            ("Ulisses Moraes", "682.052.589-37", e.REPROVADA),
            ("Vitória Leal", "831.948.939-39", e.INSCRITA)):
        candidato = analista.cadastrar_candidato(nome, cpf, _email(nome),
                                                 hoje=dia(26))
        c = analista.inscrever(candidato, vaga, dia(25))
        for etapa, quando in ((e.TRIAGEM, 20), (e.ENTREVISTA, 12)):
            if ate is e.INSCRITA or (ate is e.TRIAGEM
                                     and etapa is e.ENTREVISTA):
                break
            if ate is e.REPROVADA and etapa is e.ENTREVISTA:
                analista.mover_candidatura(
                    c, e.REPROVADA, "Sem experiência com campanhas pagas",
                    dia(quando))
                break
            analista.mover_candidatura(c, etapa, hoje=dia(quando))
        if ate is e.APROVADA:
            analista.mover_candidatura(c, e.APROVADA,
                                       "Ótima entrevista com a Vanessa",
                                       dia(5))

    cancelada = analista.criar_vaga(
        empresa.buscar_cargo("Vendedor"), empresa.buscar_setor("Vendas"),
        "Vender os planos anuais para pequenas empresas", False, dia(120))
    candidato = analista.cadastrar_candidato(
        "Wagner Pacheco", "494.821.416-79", "wagner.pacheco@email.com",
        hoje=dia(115))
    analista.inscrever(candidato, cancelada, dia(115))
    analista.cancelar_vaga(cancelada, "Orçamento do semestre congelado",
                           dia(95))


def _pessoa(empresa: Empresa, nome: str):
    """O funcionário com exatamente esse nome."""

    return next(f for f in empresa.funcionarios() if f.nome == nome)


def _email(nome: str) -> str:
    """nome.sobrenome@cariritec.com.br, sem acentos."""

    partes = normalizar(nome).split()
    return f"{partes[0]}.{partes[-1]}@cariritec.com.br"


def _mes_da_folha_de_exemplo() -> Competencia:
    """O mês passado, ou o último mês com tabelas de INSS e IRRF.

    No começo de um ano, as tabelas novas ainda não existem; aí o
    exemplo usa dezembro do ano das últimas tabelas, e continua
    funcionando sem esperar a portaria.
    """

    mes_passado = Competencia.de_data(date.today().replace(day=1)
                                      - timedelta(days=1))
    ano = TabelasFiscais.mais_recente_ate(mes_passado.ano).ano
    return mes_passado if ano == mes_passado.ano else Competencia(ano, 12)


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
        _ferias_tiradas(funcionario, aprovador, date.today(), abertos)


def _ferias_tiradas(funcionario, aprovador: int, ate: date,
                    abertos: int = 1):
    """Marca como tiradas as férias dos períodos completos até a data,
    menos os últimos abertos."""

    periodos = funcionario.periodos_aquisitivos(ate)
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
    """As faltas simuladas: Elias, Helena e, na empresa completa,
    Eduardo (na primeira terça-feira, com atestado).
    """

    if nome == "Eduardo Matos":
        return dia == _quarta_da_primeira_semana() - timedelta(days=1)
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
    elif nome == "Lucas Pereira" and dia.weekday() == 3:
        saida = time(19)
    elif nome == "Daniela Pires" and dia.weekday() == 0:
        saida = time(16)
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
