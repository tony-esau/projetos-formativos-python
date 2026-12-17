"""Os menus do RH: funcionários, setores e cargos, e gerência."""

from collections.abc import Callable
from datetime import datetime

from rh.excecoes import CpfDuplicado
from rh.formatacao import formatar_cpf, formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor
from rh.validacao import validar_cpf, validar_email, validar_telefone

from interface import entrada, tela
from interface.menu import Opcao, rodar_menu
from interface.menu_afastamentos import escolher_tipo, validar_atestados
from interface.menu_avisos import mostrar_avisos, texto_da_opcao
from interface.menu_ferias import decidir_ferias
from interface.menu_folha import (aprovar_folha, escolher_vinculo,
                                  gerar_folha, marcar_como_paga,
                                  simular_liquido, ver_folha)
from interface.menu_funcionario import (mostrar_eventos, mostrar_ficha,
                                        opcoes_do_funcionario)


# ---------------- escolhas reaproveitadas ----------------
def escolher_funcionario(empresa: Empresa,
                         titulo: str = "Funcionários ativos"
                         ) -> Funcionario | None:
    """Lista os ativos e devolve o escolhido pela matrícula, ou None."""

    listar_funcionarios(empresa.funcionarios_ativos())
    matricula = entrada.ler_inteiro(f"\n{titulo}: matrícula (0 cancela)",
                                    minimo=0)
    if matricula == 0:
        return None
    return empresa.buscar_por_matricula(matricula)


def escolher_setor(empresa: Empresa) -> Setor | None:
    """Mostra os setores numerados e devolve o escolhido, ou None."""

    return entrada.escolher_item("Setores", empresa.setores())


def escolher_cargo(empresa: Empresa) -> Cargo | None:
    """Mostra os cargos numerados e devolve o escolhido, ou None."""

    return entrada.escolher_item("Cargos", empresa.cargos())


def ler_salario_do_cargo(cargo: Cargo):
    """Lê um salário até ele caber na faixa do cargo."""

    print(f"Faixa do cargo: {formatar_moeda(cargo.salario_minimo)} a "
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
                 ("Cargo", 16), ("Setor", 12), ("Situação", 9)], linhas)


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
        print()
        mostrar_ficha(empresa.buscar_por_matricula(matricula), empresa)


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


def desligar(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário e o desliga, depois de confirmar."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    if funcionario is usuario:
        tela.erro("Você não pode desligar a si mesmo(a).")
        return
    data = entrada.ler_data("Data do desligamento")
    if entrada.confirmar(f"Desligar {funcionario.nome}?"):
        usuario.desligar(funcionario, data)
        tela.sucesso(f"{funcionario.nome} foi desligado(a).")


def reajustar(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário e troca o salário."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    print(f"\nSalário atual: {formatar_moeda(funcionario.salario)}")
    salario = ler_salario_do_cargo(funcionario.cargo)
    usuario.reajustar_salario(funcionario, salario)
    tela.sucesso(f"Novo salário: {formatar_moeda(salario)}.")


def alterar_cargo(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário, o novo cargo e o salário nesse cargo."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    cargo = escolher_cargo(empresa)
    if cargo is None:
        return
    salario = ler_salario_do_cargo(cargo)
    usuario.alterar_cargo(funcionario, cargo, salario)
    tela.sucesso(f"{funcionario.nome} agora é {cargo.nome}.")


def alterar_vinculo(empresa: Empresa, usuario: AnalistaRH):
    """Escolhe um funcionário e o novo vínculo."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is None:
        return
    print(f"\nVínculo atual: {funcionario.vinculo}")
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
    print(f"\nDependentes hoje: {funcionario.dependentes_ir}")
    quantidade = entrada.ler_inteiro("Quantos dependentes", 0, 20)
    usuario.definir_dependentes(funcionario, quantidade)
    tela.sucesso(f"{funcionario.nome}: {quantidade} dependente(s).")


def simular(empresa: Empresa):
    """Simula o salário líquido de um funcionário."""

    funcionario = escolher_funcionario(empresa)
    if funcionario is not None:
        print()
        simular_liquido(funcionario)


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
    """O submenu das ações sobre funcionários."""

    rodar_menu("Funcionários", [
        Opcao("Listar ativos",
              lambda: listar_funcionarios(empresa.funcionarios_ativos())),
        Opcao("Listar todos, com os desligados",
              lambda: listar_funcionarios(empresa.funcionarios())),
        Opcao("Ver ficha e histórico", lambda: ver_ficha(empresa)),
        Opcao("Admitir", lambda: admitir(empresa, usuario)),
        Opcao("Desligar", lambda: desligar(empresa, usuario)),
        Opcao("Reajustar salário", lambda: reajustar(empresa, usuario)),
        Opcao("Alterar cargo", lambda: alterar_cargo(empresa, usuario)),
        Opcao("Transferir de setor",
              lambda: transferir(empresa, usuario)),
        Opcao("Redefinir senha",
              lambda: redefinir_senha(empresa, usuario)),
        Opcao("Validar atestados", lambda: validar_atestados(usuario)),
        Opcao("Registrar afastamento",
              lambda: registrar_afastamento(empresa, usuario)),
        Opcao("Lançar batida esquecida",
              lambda: lancar_batida(empresa, usuario)),
        Opcao("Alterar vínculo", lambda: alterar_vinculo(empresa, usuario)),
        Opcao("Definir dependentes (IRRF)",
              lambda: definir_dependentes(empresa, usuario)),
        Opcao("Simular salário líquido", lambda: simular(empresa)),
    ], depois=salvar)


def menu_folha(empresa: Empresa, usuario: AnalistaRH, salvar: Salvar):
    """O submenu da folha de pagamento."""

    rodar_menu("Folha de pagamento", [
        Opcao("Gerar ou refazer a folha de um mês",
              lambda: gerar_folha(usuario)),
        Opcao("Ver uma folha e os holerites", lambda: ver_folha(empresa)),
        Opcao("Marcar uma folha como paga",
              lambda: marcar_como_paga(empresa, usuario)),
    ], depois=salvar)


def menu_organizacao(empresa: Empresa, usuario: AnalistaRH,
                     salvar: Salvar):
    """O submenu de setores e cargos."""

    rodar_menu("Setores e cargos", [
        Opcao("Listar setores", lambda: listar_setores(empresa)),
        Opcao("Listar cargos", lambda: listar_cargos(empresa)),
        Opcao("Cadastrar setor", lambda: cadastrar_setor(usuario)),
        Opcao("Cadastrar cargo", lambda: cadastrar_cargo(usuario)),
        Opcao("Ver registro de mudanças da empresa",
              lambda: ver_registro_da_empresa(empresa)),
    ], depois=salvar)


def menu_gerencia(empresa: Empresa, usuario: GerenteRH, salvar: Salvar):
    """O submenu de decisões, que só o GerenteRH vê."""

    rodar_menu("Gerência", [
        Opcao("Promover a gestor", lambda: promover(empresa, usuario)),
        Opcao("Definir gestor de um setor",
              lambda: definir_gestor(empresa, usuario)),
        Opcao("Definir faixa salarial de um cargo",
              lambda: definir_faixa(empresa, usuario)),
        Opcao("Decidir férias de quem não tem gestor",
              lambda: decidir_ferias(usuario)),
        Opcao("Aprovar a folha de um mês",
              lambda: aprovar_folha(empresa, usuario)),
    ], depois=salvar)


def menu_rh(empresa: Empresa, usuario: AnalistaRH, salvar: Salvar,
            avisos: list | None = None):
    """O menu principal do RH. O GerenteRH vê a opção Gerência.

    salvar é chamada depois de cada ação que deu certo.
    """

    avisos = avisos or []
    opcoes = [
        Opcao(texto_da_opcao(avisos), lambda: mostrar_avisos(avisos)),
        Opcao("Funcionários",
              lambda: menu_funcionarios(empresa, usuario, salvar),
              submenu=True),
        Opcao("Setores e cargos",
              lambda: menu_organizacao(empresa, usuario, salvar),
              submenu=True),
        Opcao("Folha de pagamento",
              lambda: menu_folha(empresa, usuario, salvar), submenu=True),
    ]
    if isinstance(usuario, GerenteRH):
        opcoes.append(Opcao("Gerência",
                            lambda: menu_gerencia(empresa, usuario, salvar),
                            submenu=True))
    opcoes.append(Opcao(
        "Meus dados",
        lambda: rodar_menu("Meus dados",
                           opcoes_do_funcionario(usuario, empresa=empresa),
                           depois=salvar),
        submenu=True))
    rodar_menu(f"{usuario.nome} · {usuario.papel()}", opcoes, "Sair")
