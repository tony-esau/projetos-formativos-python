"""Os menus do RH: funcionários, setores e cargos, e gerência."""

from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

from rh.excecoes import CpfDuplicado
from rh.folha.competencia import Competencia
from rh.folha.folha_pagamento import StatusFolha
from rh.folha.rescisao import MotivoRescisao, Rescisao
from rh.formatacao import formatar_cpf, formatar_horas, formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor
from rh.validacao import validar_cpf, validar_email, validar_telefone

from interface import backups, entrada, importacao, tela
from interface.documentos import declaracao_de_vinculo, termo_de_rescisao
from interface.menu import Opcao, Secao, rodar_menu
from interface.menu_afastamentos import escolher_tipo, validar_atestados
from interface.menu_avisos import mostrar_avisos, texto_da_opcao
from interface.menu_beneficios import ler_beneficio, mostrar_beneficios
from interface.menu_desempenho import mostrar_desempenho, opcoes_de_lider
from interface.menu_ferias import decidir_ferias
from interface.menu_folha import (aprovar_folha, escolher_vinculo,
                                  gerar_decimo_terceiro, gerar_folha,
                                  holerites_em_pdf, marcar_como_paga,
                                  mostrar_itens, simular_liquido,
                                  ver_folha)
from interface.menu_funcionario import (mostrar_eventos, mostrar_ficha,
                                        opcoes_do_funcionario,
                                        subtitulo_do_dia)
from interface.menu_recrutamento import menu_recrutamento
from interface.menu_relatorios import menu_relatorios


# ---------------- escolhas reaproveitadas ----------------
def escolher_funcionario(empresa: Empresa,
                         titulo: str = "Funcionários ativos"
                         ) -> Funcionario | None:
    """Lista os ativos e devolve o escolhido, ou None.

    Aceita a matrícula ou um pedaço do nome. Se o nome bater com mais
    de uma pessoa, mostra só essas para escolher.
    """

    listar_funcionarios(empresa.funcionarios_ativos())
    while True:
        texto = entrada.ler_texto(
            f"\n{titulo}: matrícula ou parte do nome (0 cancela)")
        if texto == "0":
            return None
        if texto.isdigit():
            return empresa.buscar_por_matricula(int(texto))
        achados = empresa.buscar_por_nome(texto)
        if len(achados) == 1:
            return achados[0]
        if achados:
            return entrada.escolher_item(
                "Mais de uma pessoa", achados,
                lambda f: f"{f.nome}, matrícula {f.matricula} "
                          f"({f.setor.nome})")
        tela.erro(f"Ninguém ativo tem \"{texto}\" no nome.")


def escolher_setor(empresa: Empresa) -> Setor | None:
    """Mostra os setores numerados e devolve o escolhido, ou None."""

    return entrada.escolher_item("Setores", empresa.setores())


def escolher_cargo(empresa: Empresa) -> Cargo | None:
    """Mostra os cargos numerados e devolve o escolhido, ou None."""

    return entrada.escolher_item("Cargos", empresa.cargos())


def ler_salario_do_cargo(cargo: Cargo):
    """Lê um salário até ele caber na faixa do cargo."""

    tela.texto(f"Faixa do cargo: {formatar_moeda(cargo.salario_minimo)} a "
               f"{formatar_moeda(cargo.salario_maximo)}")
    while True:
        salario = entrada.ler_decimal("Salário")
        if cargo.aceita_salario(salario):
            return salario
        tela.erro("O salário precisa estar dentro da faixa do cargo.")


# ---------------- listas ----------------
def listar_funcionarios(funcionarios: list[Funcionario]):
    """Mostra uma tabela com os funcionários recebidos."""

    linhas = [[str(f.matricula), f.nome, f.papel(), f.cargo.nome,
               f.setor.nome, "ativo" if f.ativo else "desligado"]
              for f in funcionarios]
    tela.tabela([("Matr.", 5), ("Nome", 20), ("Papel", 14),
                 ("Cargo", 25), ("Setor", 12), ("Situação", 9)], linhas)


def listar_setores(empresa: Empresa):
    """Mostra os setores com o gestor e a quantidade de pessoas."""

    linhas = [[s.nome, s.gestor.nome if s.gestor else "-", str(len(s))]
              for s in empresa.setores()]
    tela.tabela([("Setor", 20), ("Gestor", 24), ("Pessoas", 7)], linhas)


def listar_cargos(empresa: Empresa):
    """Mostra os cargos com a faixa salarial."""

    linhas = [[c.nome, formatar_moeda(c.salario_minimo),
               formatar_moeda(c.salario_maximo)]
              for c in empresa.cargos()]
    tela.tabela([("Cargo", 24), ("Mínimo", 14), ("Máximo", 14)], linhas)


# ---------------- ações sobre funcionários ----------------
def ver_ficha(empresa: Empresa):
    """Mostra a ficha completa de qualquer funcionário, até desligado."""

    listar_funcionarios(empresa.funcionarios())
    matricula = entrada.ler_inteiro("\nMatrícula (0 cancela)", minimo=0)
    if matricula:
        tela.texto()
        mostrar_ficha(empresa.buscar_por_matricula(matricula), empresa)


def emitir_declaracao(empresa: Empresa, usuario: AnalistaRH):
    """Gera a declaração de vínculo de qualquer funcionário, assinada
    por quem está usando o sistema.
    """

    listar_funcionarios(empresa.funcionarios())
    matricula = entrada.ler_inteiro("\nMatrícula (0 cancela)", minimo=0)
    if matricula:
        declaracao_de_vinculo(empresa.buscar_por_matricula(matricula),
                              empresa, usuario)


def admitir(empresa: Empresa, usuario: AnalistaRH):
    """Pergunta os dados e admite um funcionário novo."""

    nome = entrada.ler_texto("Nome completo")
    cpf = entrada.ler_validado("CPF", validar_cpf)
    if empresa.cpf_em_uso(cpf):
        raise CpfDuplicado(f"O CPF {formatar_cpf(cpf)} já é de um "
                           f"funcionário ativo.")
    cargo = escolher_cargo(empresa)
    if cargo is None:
        return
    setor = escolher_setor(empresa)
    if setor is None:
        return
    salario = ler_salario_do_cargo(cargo)
    vinculo = escolher_vinculo()
    if vinculo is None:
        return
    data = entrada.ler_data("Data de admissão")
    email = entrada.ler_validado("E-mail (Enter pula)", validar_email,
                                 obrigatorio=False)
    telefone = entrada.ler_validado("Telefone (Enter pula)",
                                    validar_telefone, obrigatorio=False)
    novo = usuario.admitir(nome, cpf, cargo, setor, salario, data, email,
                           telefone, vinculo)
    tela.sucesso(f"{novo.nome} admitido(a) com a matrícula "
                 f"{novo.matricula}.")


def mostrar_rescisao(rescisao: Rescisao):
    """O resumo da saída e a tabela das verbas, como num holerite."""

    tela.secao(rescisao.motivo.value)
    aviso = (f"{rescisao.dias_de_aviso} dias, indenizado (o contrato vai "
             f"até {rescisao.data_projetada:%d/%m/%Y})"
             if rescisao.aviso_indenizado else "não indenizado")
    tela.ficha([("Saída", f"{rescisao.data:%d/%m/%Y}"),
                ("Aviso prévio", aviso)])
    tela.texto()
    mostrar_itens(list(rescisao.itens))
    if not rescisao.saldo_na_rescisao:
        tela.info(f"O saldo de {rescisao.data:%m/%Y} já foi pago na folha "
                  f"do mês e não entra aqui.")
    if rescisao.tabela_ano != rescisao.data.year:
        tela.aviso(f"INSS e IRRF calculados com as tabelas de "
                   f"{rescisao.tabela_ano}.")


def desligar(empresa: Empresa, usuario: AnalistaRH):
    """Desliga alguém com o cálculo da rescisão.

    Primeiro mostra a prévia, sem mudar nada; o desligamento só
    acontece depois da confirmação.
    """

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    if funcionario is usuario:
        tela.erro("Você não pode desligar a si mesmo(a).")
        return
    data = entrada.ler_data("Último dia de trabalho")
    motivo = entrada.escolher_item("Motivo da saída", list(MotivoRescisao),
                                   lambda m: m.value)
    if motivo is None:
        return
    indenizado = False
    if motivo.tem_aviso_indenizado and funcionario.vinculo.CHAVE == "CLT":
        indenizado = entrada.confirmar(
            "\nO aviso prévio vai ser indenizado (a pessoa não trabalha "
            "os dias do aviso)?")
    tela.texto()
    mostrar_rescisao(usuario.calcular_rescisao(funcionario, data, motivo,
                                               indenizado))
    if not entrada.confirmar(f"\nDesligar {funcionario.nome} com esta "
                             f"rescisão?"):
        return
    rescisao = usuario.rescindir(funcionario, data, motivo, indenizado)
    tela.sucesso(f"{funcionario.nome} foi desligado(a). {rescisao}.")
    folha = empresa.folha_de(Competencia.de_data(data))
    if folha is not None and folha.status is StatusFolha.RASCUNHO:
        tela.aviso(f"A folha de {folha.competencia} é rascunho: refaça-a, "
                   f"porque o saldo do mês agora está na rescisão.")
    if entrada.confirmar("Gerar o termo de rescisão em PDF?"):
        termo_de_rescisao(funcionario, empresa)


def ver_rescisao(empresa: Empresa):
    """Mostra a rescisão de quem saiu e oferece o termo em PDF."""

    com_rescisao = [f for f in empresa.funcionarios()
                    if f.rescisao is not None]
    funcionario = entrada.escolher_item(
        "Rescisões", com_rescisao,
        lambda f: f"{f.nome}, matrícula {f.matricula}: {f.rescisao}")
    if funcionario is None:
        return
    tela.texto()
    mostrar_rescisao(funcionario.rescisao)
    if entrada.confirmar("\nGerar o termo de rescisão em PDF?"):
        termo_de_rescisao(funcionario, empresa)


def alterar_vinculo(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário e o novo vínculo."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    tela.texto(f"\nVínculo atual: {funcionario.vinculo}")
    vinculo = escolher_vinculo()
    if vinculo is None:
        return
    usuario.alterar_vinculo(funcionario, vinculo)
    tela.sucesso(f"{funcionario.nome} agora tem vínculo {vinculo}.")


def definir_dependentes(empresa: Empresa, usuario: AnalistaRH):
    """Troca a quantidade de dependentes para o IRRF."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    tela.texto(f"\nDependentes hoje: {funcionario.dependentes_ir}")
    quantidade = entrada.ler_inteiro("Quantos dependentes", 0, 20)
    usuario.definir_dependentes(funcionario, quantidade)
    tela.sucesso(f"{funcionario.nome}: {quantidade} dependente(s).")


def simular(empresa: Empresa):
    """Simula o salário líquido de um funcionário."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is not None:
        tela.texto()
        simular_liquido(funcionario)


# ---------------- benefícios ----------------
def conceder_beneficio(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário e o benefício a conceder."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    beneficio = ler_beneficio()
    if beneficio is None:
        return
    usuario.conceder_beneficio(funcionario, beneficio)
    tela.sucesso(f"{beneficio} concedido a {funcionario.nome}.")


def retirar_beneficio(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário e um dos benefícios dele."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    beneficio = entrada.escolher_item("Benefícios",
                                      funcionario.beneficios())
    if beneficio is not None:
        usuario.retirar_beneficio(funcionario, beneficio.nome)
        tela.sucesso(f"{beneficio.nome} retirado de {funcionario.nome}.")


def ver_beneficios(empresa: Empresa):
    """Mostra os benefícios de um funcionário."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is not None:
        tela.texto()
        mostrar_beneficios(funcionario)


# ---------------- reajustes ----------------
def solicitar_reajuste(empresa: Empresa, usuario: AnalistaRH):
    """Pede um reajuste, com ou sem mudança de cargo, à gerência."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    tela.texto(f"\nHoje: {funcionario.cargo.nome}, "
               f"{formatar_moeda(funcionario.salario)}")
    cargo = None
    if entrada.confirmar("Muda de cargo também?"):
        cargo = escolher_cargo(empresa)
        if cargo is None:
            return
    salario = ler_salario_do_cargo(cargo or funcionario.cargo)
    justificativa = entrada.ler_texto("Justificativa")
    pedido = usuario.solicitar_reajuste(funcionario, salario,
                                        justificativa, cargo)
    tela.sucesso(f"Pedido feito: {pedido}. Agora a gerência decide.")


def decidir_reajustes(empresa: Empresa, usuario: GerenteRH):
    """Mostra os pedidos pendentes e aprova ou recusa um deles."""

    pedido = entrada.escolher_item("Pedidos de reajuste",
                                   empresa.reajustes_pendentes())
    if pedido is None:
        return
    tela.texto(f"\nJustificativa: {pedido.justificativa}")
    if entrada.confirmar("Aprovar?"):
        usuario.aprovar_reajuste(pedido)
        tela.sucesso("Reajuste aprovado e aplicado.")
    else:
        usuario.recusar_reajuste(pedido, entrada.ler_texto("Motivo"))
        tela.sucesso("Reajuste recusado.")


def reajuste_coletivo(empresa: Empresa, usuario: GerenteRH):
    """Aplica o mesmo percentual a todos os ativos CLT."""

    percentual = entrada.ler_decimal("Percentual de reajuste (ex.: 5,5)")
    justificativa = entrada.ler_texto("Justificativa (ex.: dissídio 2027)")
    if entrada.confirmar(f"Reajustar em {percentual}% todos os ativos "
                         f"CLT?"):
        total = usuario.aplicar_reajuste_coletivo(percentual, justificativa)
        tela.sucesso(f"{total} funcionário(s) reajustado(s).")


# ---------------- desempenho ----------------
def ver_desempenho(empresa: Empresa):
    """Mostra as avaliações, metas e treinamentos de um funcionário."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is not None:
        mostrar_desempenho(funcionario, empresa)


def registrar_treinamento(empresa: Empresa, usuario: AnalistaRH):
    """Registra um treinamento já concluído."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    nome = entrada.ler_texto("Nome do treinamento")
    horas = entrada.ler_inteiro("Carga horária (horas)", 1, 2000)
    data = entrada.ler_data("Concluído em")
    treinamento = usuario.registrar_treinamento(funcionario, nome, horas,
                                                data)
    tela.sucesso(f"{funcionario.nome}: {treinamento}.")


def transferir(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário e o setor para onde ele vai."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    setor = escolher_setor(empresa)
    if setor is None:
        return
    usuario.transferir(funcionario, setor)
    tela.sucesso(f"{funcionario.nome} foi para o setor {setor.nome}.")


def redefinir_senha(empresa: Empresa, usuario: AnalistaRH):
    """Apaga a senha de quem esqueceu, depois de confirmar."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    if entrada.confirmar(f"Apagar a senha de {funcionario.nome}?"):
        usuario.redefinir_senha(funcionario)
        tela.sucesso("Senha apagada. No próximo acesso, a pessoa cria "
                     "uma nova.")


def ver_registro_da_empresa(empresa: Empresa):
    """Mostra as mudanças em setores, cargos, faixas e gestores."""

    mostrar_eventos(empresa.registro(), empresa)


def lancar_batida(empresa: Empresa, usuario: AnalistaRH):
    """Lança uma batida esquecida, com o dia e a hora informados."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    dia = entrada.ler_data("Dia da batida")
    hora = entrada.ler_hora("Hora da batida")
    # astimezone() põe o fuso do computador, como nas batidas normais.
    quando = datetime.combine(dia, hora).astimezone()
    registro = usuario.lancar_batida(funcionario, quando)
    tela.sucesso(f"{registro} de {dia:%d/%m/%Y} lançada para "
                 f"{funcionario.nome}.")


def pagar_horas_extras(empresa: Empresa, usuario: AnalistaRH):
    """Transforma horas do banco em pagamento na folha de um mês."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    saldo = funcionario.saldo_banco_de_horas()
    tela.texto(f"\nBanco de horas de {funcionario.nome}: "
               f"{formatar_horas(saldo, sinal=True)}")
    tela.texto("Cada hora vale o salário / 220, mais 50%.")
    hora = entrada.ler_hora("Quantas horas pagar")
    horas = timedelta(hours=hora.hour, minutes=hora.minute)
    competencia = entrada.ler_competencia("Na folha do mês")
    pagamento = usuario.pagar_horas_extras(funcionario, horas, competencia,
                                           entrada.hoje())
    tela.sucesso(f"{pagamento.descricao()}: "
                 f"{formatar_moeda(pagamento.valor(funcionario.salario))}"
                 f" na folha de {competencia}. Gere (ou refaça) essa "
                 f"folha para o valor entrar.")


def registrar_afastamento(empresa: Empresa, usuario: AnalistaRH):
    """Registra um afastamento sem atestado, como uma licença."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    tipo = escolher_tipo()
    if tipo is None:
        return
    inicio = entrada.ler_data("Primeiro dia")
    fim = entrada.ler_data("Último dia")
    afastamento = usuario.registrar_afastamento(funcionario, tipo, inicio,
                                                fim)
    tela.sucesso(f"Afastamento registrado: {afastamento}.")


# ---------------- setores e cargos ----------------
def cadastrar_setor(usuario: AnalistaRH):
    """Pergunta o nome e cadastra um setor."""

    setor = usuario.cadastrar_setor(entrada.ler_texto("Nome do setor"))
    tela.sucesso(f"Setor {setor.nome} cadastrado.")


def cadastrar_cargo(usuario: AnalistaRH):
    """Pergunta o nome e a faixa e cadastra um cargo."""

    nome = entrada.ler_texto("Nome do cargo")
    minimo = entrada.ler_decimal("Salário mínimo")
    maximo = entrada.ler_decimal("Salário máximo")
    cargo = usuario.cadastrar_cargo(nome, minimo, maximo)
    tela.sucesso(f"Cargo cadastrado: {cargo}.")


# ---------------- gerência (só o GerenteRH) ----------------
def promover(empresa: Empresa, usuario: GerenteRH):
    """Promove um funcionário comum a gestor de um setor."""

    funcionario = escolher_funcionario(empresa, "Quem será promovido(a)")
    if funcionario is None:
        return
    setor = escolher_setor(empresa)
    if setor is None:
        return
    gestor = usuario.promover_a_gestor(funcionario, setor)
    tela.sucesso(f"{gestor.nome} agora é gestor(a) do setor {setor.nome}.")


def promover_a_analista(empresa: Empresa, usuario: GerenteRH):
    """Dá o papel de analista de RH a um funcionário comum."""

    comuns = [f for f in empresa.funcionarios_ativos()
              if type(f) is Funcionario]
    funcionario = entrada.escolher_item(
        "Funcionários comuns", comuns,
        lambda f: f"{f.nome} ({f.cargo.nome}, {f.setor.nome})")
    if funcionario is None:
        return
    if entrada.confirmar(f"{funcionario.nome} vai poder admitir, desligar "
                         f"e gerar a folha. Confirmar?"):
        analista = usuario.promover_a_analista_rh(funcionario)
        tela.sucesso(f"{analista.nome} agora é analista de RH. O menu "
                     f"muda na próxima entrada.")


def definir_gestor(empresa: Empresa, usuario: GerenteRH):
    """Põe um gestor que já existe à frente de um setor."""

    gestores = [f for f in empresa.funcionarios_ativos()
                if isinstance(f, Gestor)]
    gestor = entrada.escolher_item("Gestores", gestores)
    if gestor is None:
        return
    setor = escolher_setor(empresa)
    if setor is None:
        return
    usuario.definir_gestor(setor, gestor)
    tela.sucesso(f"{gestor.nome} agora gerencia o setor {setor.nome}.")


def definir_faixa(empresa: Empresa, usuario: GerenteRH):
    """Troca a faixa salarial de um cargo."""

    cargo = escolher_cargo(empresa)
    if cargo is None:
        return
    minimo = entrada.ler_decimal("Novo salário mínimo")
    maximo = entrada.ler_decimal("Novo salário máximo")
    usuario.definir_faixa_salarial(cargo, minimo, maximo)
    tela.sucesso(f"Nova faixa: {cargo}.")


# ---------------- os menus ----------------
Salvar = Callable[[], None]


def menu_funcionarios(empresa: Empresa, usuario: AnalistaRH,
                      salvar: Salvar):
    """O submenu do cadastro: admitir, desligar, transferir."""

    rodar_menu("Funcionários", [
        Secao("Consultar"),
        Opcao("Listar ativos",
              lambda: listar_funcionarios(empresa.funcionarios_ativos())),
        Opcao("Listar todos, com os desligados",
              lambda: listar_funcionarios(empresa.funcionarios())),
        Opcao("Ver ficha e histórico", lambda: ver_ficha(empresa)),
        Opcao("Ver a rescisão de quem saiu",
              lambda: ver_rescisao(empresa)),
        Opcao("Emitir declaração de vínculo (PDF)",
              lambda: emitir_declaracao(empresa, usuario)),
        Secao("Movimentar"),
        Opcao("Admitir", lambda: admitir(empresa, usuario)),
        Opcao("Admitir várias pessoas de uma planilha",
              lambda: importacao.importar_planilha(empresa, usuario)),
        Opcao("Baixar o modelo da planilha",
              lambda: importacao.baixar_modelo(empresa)),
        Opcao("Desligar, com o cálculo da rescisão",
              lambda: desligar(empresa, usuario)),
        Opcao("Transferir de setor",
              lambda: transferir(empresa, usuario)),
        Secao("Acesso"),
        Opcao("Redefinir senha",
              lambda: redefinir_senha(empresa, usuario)),
    ], depois=salvar)


def menu_ponto(empresa: Empresa, usuario: AnalistaRH, salvar: Salvar):
    """O submenu de ponto, atestados e afastamentos."""

    rodar_menu("Ponto e afastamentos", [
        Secao("Atestados e afastamentos"),
        Opcao("Validar atestados", lambda: validar_atestados(usuario)),
        Opcao("Registrar afastamento",
              lambda: registrar_afastamento(empresa, usuario)),
        Secao("Ponto e banco de horas"),
        Opcao("Lançar batida esquecida",
              lambda: lancar_batida(empresa, usuario)),
        Opcao("Pagar horas do banco como hora extra",
              lambda: pagar_horas_extras(empresa, usuario)),
    ], depois=salvar)


def menu_remuneracao(empresa: Empresa, usuario: AnalistaRH,
                     salvar: Salvar):
    """O submenu do que muda o salário: reajuste, vínculo, benefícios."""

    rodar_menu("Salários e benefícios", [
        Secao("Salário e contrato"),
        Opcao("Pedir reajuste ou mudança de cargo",
              lambda: solicitar_reajuste(empresa, usuario)),
        Opcao("Alterar vínculo (CLT, estágio, PJ)",
              lambda: alterar_vinculo(empresa, usuario)),
        Opcao("Definir dependentes (IRRF)",
              lambda: definir_dependentes(empresa, usuario)),
        Secao("Benefícios"),
        Opcao("Ver benefícios", lambda: ver_beneficios(empresa)),
        Opcao("Conceder benefício",
              lambda: conceder_beneficio(empresa, usuario)),
        Opcao("Retirar benefício",
              lambda: retirar_beneficio(empresa, usuario)),
        Secao("Simulação"),
        Opcao("Simular salário líquido", lambda: simular(empresa)),
    ], depois=salvar)


def menu_desempenho(empresa: Empresa, usuario: AnalistaRH,
                    salvar: Salvar):
    """O submenu de desempenho. A gerente de RH também avalia quem
    não tem gestor (e os próprios gestores)."""

    itens = [
        Secao("Consultar e registrar"),
        Opcao("Ver o desempenho de um funcionário",
              lambda: ver_desempenho(empresa)),
        Opcao("Registrar treinamento",
              lambda: registrar_treinamento(empresa, usuario)),
    ]
    if isinstance(usuario, GerenteRH):
        itens.append(Secao("Avaliações e metas"))
        itens += opcoes_de_lider(usuario, empresa, "sem gestor ou gestor")
    rodar_menu("Desempenho", itens, depois=salvar)


def menu_folha(empresa: Empresa, usuario: AnalistaRH, salvar: Salvar):
    """O submenu da folha de pagamento."""

    rodar_menu("Folha de pagamento", [
        Secao("Gerar"),
        Opcao("Gerar ou refazer a folha de um mês",
              lambda: gerar_folha(usuario, empresa)),
        Opcao("Gerar ou refazer o 13º salário",
              lambda: gerar_decimo_terceiro(usuario, empresa)),
        Secao("Acompanhar"),
        Opcao("Ver uma folha e os holerites", lambda: ver_folha(empresa)),
        Opcao("Imprimir os holerites de uma folha (PDF)",
              lambda: holerites_em_pdf(empresa)),
        Opcao("Marcar uma folha como paga",
              lambda: marcar_como_paga(empresa, usuario)),
    ], depois=salvar)


def menu_organizacao(empresa: Empresa, usuario: AnalistaRH,
                     salvar: Salvar):
    """O submenu de setores e cargos."""

    rodar_menu("Setores e cargos", [
        Secao("Consultar"),
        Opcao("Listar setores", lambda: listar_setores(empresa)),
        Opcao("Listar cargos", lambda: listar_cargos(empresa)),
        Secao("Cadastrar"),
        Opcao("Cadastrar setor", lambda: cadastrar_setor(usuario)),
        Opcao("Cadastrar cargo", lambda: cadastrar_cargo(usuario)),
        Secao("Auditoria"),
        Opcao("Ver registro de mudanças da empresa",
              lambda: ver_registro_da_empresa(empresa)),
    ], depois=salvar)


def menu_gerencia(empresa: Empresa, usuario: GerenteRH, salvar: Salvar,
                  arquivo: Path | None = None):
    """O submenu de decisões, que só o GerenteRH vê.

    Com o arquivo dos dados, aparecem também os backups.
    """

    dados = [] if arquivo is None else [
        Secao("Dados"),
        Opcao("Ver os backups", lambda: backups.mostrar_backups(arquivo)),
        Opcao("Fazer um backup agora", lambda: backups.fazer_agora(arquivo)),
        Opcao("Restaurar um backup", lambda: backups.restaurar(arquivo)),
    ]
    rodar_menu("Gerência", [
        Secao("Pessoas e cargos"),
        Opcao("Promover a gestor", lambda: promover(empresa, usuario)),
        Opcao("Promover a analista de RH",
              lambda: promover_a_analista(empresa, usuario)),
        Opcao("Definir gestor de um setor",
              lambda: definir_gestor(empresa, usuario)),
        Opcao("Definir faixa salarial de um cargo",
              lambda: definir_faixa(empresa, usuario)),
        Secao("Aprovações"),
        Opcao("Decidir férias de quem não tem gestor",
              lambda: decidir_ferias(usuario)),
        Opcao("Aprovar a folha de um mês",
              lambda: aprovar_folha(empresa, usuario)),
        Opcao("Decidir pedidos de reajuste",
              lambda: decidir_reajustes(empresa, usuario)),
        Opcao("Reajuste coletivo (dissídio)",
              lambda: reajuste_coletivo(empresa, usuario)),
        *dados,
    ], depois=salvar)


def menu_rh(empresa: Empresa, usuario: AnalistaRH, salvar: Salvar,
            avisos: list | None = None, arquivo: Path | None = None):
    """O menu principal do RH, em grupos. O GerenteRH vê a Gerência.

    salvar é chamada depois de cada ação que deu certo.
    """

    avisos = avisos or []
    empresa_ = [
        Opcao("Setores e cargos",
              lambda: menu_organizacao(empresa, usuario, salvar),
              submenu=True),
        Opcao("Relatórios", lambda: menu_relatorios(empresa),
              submenu=True),
    ]
    if isinstance(usuario, GerenteRH):
        empresa_.append(Opcao("Gerência",
                              lambda: menu_gerencia(empresa, usuario,
                                                    salvar, arquivo),
                              submenu=True))
    itens = [
        Opcao(texto_da_opcao(avisos),
              lambda: mostrar_avisos(avisos, usuario)),
        Secao("Pessoas"),
        Opcao("Funcionários",
              lambda: menu_funcionarios(empresa, usuario, salvar),
              submenu=True),
        Opcao("Ponto e afastamentos",
              lambda: menu_ponto(empresa, usuario, salvar), submenu=True),
        Opcao("Desempenho",
              lambda: menu_desempenho(empresa, usuario, salvar),
              submenu=True),
        Opcao("Recrutamento",
              lambda: menu_recrutamento(empresa, usuario, salvar),
              submenu=True),
        Secao("Remuneração"),
        Opcao("Salários e benefícios",
              lambda: menu_remuneracao(empresa, usuario, salvar),
              submenu=True),
        Opcao("Folha de pagamento",
              lambda: menu_folha(empresa, usuario, salvar), submenu=True),
        Secao("Empresa"),
        *empresa_,
        Secao("Você"),
        Opcao("Minha área (ponto, férias, holerites...)",
              lambda: rodar_menu("Minha área",
                                 opcoes_do_funcionario(
                                     usuario, empresa=empresa,
                                     salvar=salvar),
                                 depois=salvar),
              submenu=True),
    ]
    rodar_menu(f"{usuario.nome}, {usuario.papel()}", itens, "Sair",
               subtitulo=subtitulo_do_dia(empresa), rotulo="Início")
