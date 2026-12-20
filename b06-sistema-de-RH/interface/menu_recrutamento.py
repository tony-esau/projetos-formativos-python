"""As telas do recrutamento: vagas, candidatos e etapas da seleção."""

from rh.formatacao import formatar_data, formatar_moeda
from rh.organizacao.empresa import Empresa
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor
from rh.recrutamento.candidatura import (PROXIMAS, Candidatura,
                                         EtapaSeletiva)
from rh.recrutamento.vaga import StatusVaga, Vaga

from interface import entrada, tela
from interface.menu import Opcao, Secao, rodar_menu
from interface.menu_folha import escolher_vinculo

ABERTA = StatusVaga.ABERTA


# ---------------- mostrar ----------------
def mostrar_vagas(vagas: list[Vaga]):
    """Uma tabela com as vagas."""

    tela.tabela([("Cód.", 4), ("Cargo", 20), ("Setor", 12), ("Tipo", 8),
                 ("Situação", 10), ("Em andamento", 12)],
                [[str(v.codigo), v.cargo.nome, v.setor.nome,
                  "interna" if v.interna else "externa", v.status.value,
                  str(len(v.em_andamento()))] for v in vagas])


def mostrar_vaga(vaga: Vaga):
    """A vaga, a descrição e cada candidatura com as etapas."""

    tela.secao(str(vaga))
    tela.texto(vaga.descricao)
    if vaga.motivo:
        tela.texto(f"Motivo do cancelamento: {vaga.motivo}")
    for candidatura in vaga.candidaturas():
        tipo = "funcionário" if candidatura.interna else "de fora"
        tela.texto(f"\n  {candidatura.candidato.nome} ({tipo})")
        for registro in candidatura.historico():
            obs = f": {registro.observacao}" if registro.observacao else ""
            tela.texto(f"    {formatar_data(registro.data)}  "
                       f"{registro.etapa.value}{obs}")
    if not vaga.candidaturas():
        tela.texto("\n(nenhuma candidatura ainda)")


# ---------------- escolher ----------------
def escolher_vaga(vagas: list[Vaga]) -> Vaga | None:
    """Mostra as vagas e devolve a escolhida."""

    return entrada.escolher_item("Vagas", vagas)


def escolher_candidatura(candidaturas: list[Candidatura]
                         ) -> Candidatura | None:
    """Mostra as candidaturas e devolve a escolhida."""

    return entrada.escolher_item("Candidaturas", candidaturas)


# ---------------- telas do RH ----------------
def ver_vaga(empresa: Empresa):
    """Escolhe uma vaga e mostra as candidaturas dela."""

    vaga = escolher_vaga(empresa.vagas())
    if vaga is not None:
        mostrar_vaga(vaga)


def abrir_vaga_pedida(empresa: Empresa, usuario: AnalistaRH):
    """Abre uma vaga que um gestor pediu."""

    vaga = escolher_vaga(empresa.vagas(StatusVaga.SOLICITADA))
    if vaga is not None:
        tela.texto(f"\n{vaga.descricao}")
        if entrada.confirmar("Abrir esta vaga?"):
            usuario.abrir_vaga(vaga, entrada.hoje())
            tela.sucesso(f"{vaga}")


def criar_vaga(empresa: Empresa, usuario: AnalistaRH):
    """Cria uma vaga já aberta, escolhendo cargo e setor."""

    cargo = entrada.escolher_item("Cargos", empresa.cargos())
    if cargo is None:
        return
    setor = entrada.escolher_item("Setores", empresa.setores())
    if setor is None:
        return
    descricao = entrada.ler_texto("O que a pessoa vai fazer")
    interna = entrada.confirmar("Vaga só para funcionários (interna)?")
    vaga = usuario.criar_vaga(cargo, setor, descricao, interna,
                              entrada.hoje())
    tela.sucesso(f"{vaga}")


def cancelar_vaga(empresa: Empresa, usuario: AnalistaRH):
    """Cancela uma vaga pedida ou aberta."""

    vaga = escolher_vaga([v for v in empresa.vagas()
                          if v.status in (StatusVaga.SOLICITADA, ABERTA)])
    if vaga is not None:
        usuario.cancelar_vaga(vaga, entrada.ler_texto("Motivo"),
                              entrada.hoje())
        tela.sucesso(f"{vaga}")


def cadastrar_candidato(usuario: AnalistaRH):
    """Cadastra alguém de fora."""

    nome = entrada.ler_texto("Nome")
    cpf = entrada.ler_texto("CPF")
    email = entrada.ler_texto("E-mail (Enter = sem)", obrigatorio=False)
    telefone = entrada.ler_texto("Telefone (Enter = sem)",
                                 obrigatorio=False)
    candidato = usuario.cadastrar_candidato(nome, cpf, email, telefone,
                                            entrada.hoje())
    tela.sucesso(f"{candidato.nome} cadastrado(a).")


def inscrever_candidato(empresa: Empresa, usuario: AnalistaRH):
    """Inscreve um candidato de fora numa vaga externa aberta."""

    vaga = escolher_vaga([v for v in empresa.vagas(ABERTA)
                          if not v.interna])
    if vaga is None:
        return
    candidato = entrada.escolher_item(
        "Candidatos", empresa.candidatos(),
        lambda c: f"{c.nome} ({c.email or c.telefone})")
    if candidato is not None:
        usuario.inscrever(candidato, vaga, entrada.hoje())
        tela.sucesso(f"{candidato.nome} inscrito(a) na vaga {vaga.codigo}.")


def ler_proxima_etapa(candidatura: Candidatura) -> EtapaSeletiva | None:
    """As etapas para onde a candidatura pode ir (menos a contratação,
    que tem tela própria)."""

    etapas = sorted((e for e in PROXIMAS[candidatura.etapa]
                     if e is not EtapaSeletiva.CONTRATADA),
                    key=lambda e: list(EtapaSeletiva).index(e))
    return entrada.escolher_item("Próxima etapa", etapas,
                                 lambda e: e.value)


def mover_candidatura(empresa: Empresa, usuario: AnalistaRH):
    """Passa uma candidatura para a próxima etapa."""

    vaga = escolher_vaga(empresa.vagas(ABERTA))
    if vaga is None:
        return
    candidatura = escolher_candidatura(vaga.em_andamento())
    if candidatura is None:
        return
    etapa = ler_proxima_etapa(candidatura)
    if etapa is None:
        return
    pergunta = ("Motivo (a pessoa vai receber)"
                if etapa is EtapaSeletiva.REPROVADA
                else "Observação (Enter = sem)")
    observacao = entrada.ler_texto(
        pergunta, obrigatorio=etapa is EtapaSeletiva.REPROVADA) or ""
    usuario.mover_candidatura(candidatura, etapa, observacao,
                              entrada.hoje())
    tela.sucesso(f"{candidatura}")


def contratar(empresa: Empresa, usuario: AnalistaRH):
    """Contrata quem foi aprovado numa vaga aberta."""

    vaga = escolher_vaga(empresa.vagas(ABERTA))
    if vaga is None:
        return
    aprovadas = [c for c in vaga.candidaturas()
                 if c.etapa is EtapaSeletiva.APROVADA]
    candidatura = escolher_candidatura(aprovadas)
    if candidatura is None:
        return
    cargo = vaga.cargo
    tela.texto(f"\nFaixa de {cargo.nome}: "
               f"{formatar_moeda(cargo.salario_minimo)} a "
               f"{formatar_moeda(cargo.salario_maximo)}")
    salario = entrada.ler_decimal("Salário")
    if candidatura.interna:
        tela.texto("\nFuncionário: a mudança de cargo ou de salário vai como "
                   "pedido de reajuste para a gerência aprovar.")
        funcionario = usuario.contratar(candidatura, salario,
                                        entrada.hoje())
    else:
        vinculo = escolher_vinculo()
        if vinculo is None:
            return
        data = entrada.ler_data("Data de admissão")
        funcionario = usuario.contratar(candidatura, salario, data, vinculo)
    tela.sucesso(f"{funcionario.nome} (matrícula {funcionario.matricula})"
                 f" ficou com a vaga {vaga.codigo}. A vaga foi fechada.")


def menu_recrutamento(empresa: Empresa, usuario: AnalistaRH, salvar):
    """O submenu de recrutamento do RH."""

    rodar_menu("Recrutamento", [
        Secao("Vagas"),
        Opcao("Ver todas as vagas",
              lambda: mostrar_vagas(empresa.vagas())),
        Opcao("Ver as candidaturas de uma vaga", lambda: ver_vaga(empresa)),
        Opcao("Abrir uma vaga pedida por gestor",
              lambda: abrir_vaga_pedida(empresa, usuario)),
        Opcao("Criar e abrir uma vaga",
              lambda: criar_vaga(empresa, usuario)),
        Opcao("Cancelar uma vaga", lambda: cancelar_vaga(empresa, usuario)),
        Secao("Candidatos e seleção"),
        Opcao("Cadastrar candidato de fora",
              lambda: cadastrar_candidato(usuario)),
        Opcao("Inscrever candidato numa vaga",
              lambda: inscrever_candidato(empresa, usuario)),
        Opcao("Mudar a etapa de uma candidatura",
              lambda: mover_candidatura(empresa, usuario)),
        Opcao("Contratar quem foi aprovado",
              lambda: contratar(empresa, usuario)),
    ], depois=salvar)


# ---------------- telas do gestor ----------------
def pedir_vaga(empresa: Empresa, gestor: Gestor):
    """O gestor pede uma vaga para o setor dele."""

    cargo = entrada.escolher_item("Cargos", empresa.cargos())
    if cargo is None:
        return
    descricao = entrada.ler_texto("O que a pessoa vai fazer")
    interna = entrada.confirmar("Só para funcionários (interna)?")
    vaga = gestor.solicitar_vaga(empresa, cargo, descricao, interna,
                                 entrada.hoje())
    tela.sucesso(f"{vaga}. Agora o RH abre a vaga.")


def vagas_do_setor(empresa: Empresa, gestor: Gestor):
    """As vagas do setor gerido, com as candidaturas."""

    vagas = [v for v in empresa.vagas() if v.setor is gestor.setor_gerido]
    mostrar_vagas(vagas)
    vaga = escolher_vaga(vagas) if vagas else None
    if vaga is not None:
        mostrar_vaga(vaga)


def opcoes_de_gestor(empresa: Empresa, gestor: Gestor) -> list[Opcao]:
    """As opções de vagas no menu da equipe."""

    return [Opcao("Pedir uma vaga para o setor",
                  lambda: pedir_vaga(empresa, gestor)),
            Opcao("Vagas do meu setor",
                  lambda: vagas_do_setor(empresa, gestor))]


# ---------------- telas do funcionário ----------------
def vagas_abertas(empresa: Empresa):
    """As vagas abertas, internas e externas."""

    vagas = empresa.vagas(ABERTA)
    mostrar_vagas(vagas)
    for vaga in vagas:
        tela.texto(f"\n{vaga.codigo}. {vaga.descricao}")


def candidatar(empresa: Empresa, funcionario: Funcionario):
    """O funcionário concorre a uma vaga aberta."""

    vaga = escolher_vaga(empresa.vagas(ABERTA))
    if vaga is not None:
        funcionario.candidatar(vaga, entrada.hoje())
        tela.sucesso(f"Candidatura feita à vaga {vaga.codigo}. O RH vai "
                     f"avisando cada etapa.")


def minhas_candidaturas(empresa: Empresa, funcionario: Funcionario
                        ) -> list[Candidatura]:
    """As candidaturas da pessoa, com a etapa de cada uma."""

    candidaturas = [c for v in empresa.vagas()
                    if (c := v.candidatura_de(funcionario.cpf)) is not None
                    and c.candidato is funcionario]
    tela.tabela([("Vaga", 44), ("Etapa", 14), ("Desde", 10)],
                [[f"Vaga {c.vaga.codigo}: {c.vaga.cargo.nome}, setor "
                  f"{c.vaga.setor.nome}", c.etapa.value,
                  formatar_data(c.ultima_mudanca)] for c in candidaturas])
    return candidaturas


def desistir(empresa: Empresa, funcionario: Funcionario):
    """Desiste de uma candidatura em andamento."""

    candidaturas = [c for c in minhas_candidaturas(empresa, funcionario)
                    if c.em_andamento()]
    candidatura = entrada.escolher_item(
        "Em andamento", candidaturas, lambda c: str(c.vaga))
    if candidatura is not None and entrada.confirmar("Desistir mesmo?"):
        funcionario.desistir(candidatura, entrada.hoje())
        tela.sucesso("Desistência registrada.")


def opcoes_de_vagas(empresa: Empresa,
                    funcionario: Funcionario) -> list[Opcao]:
    """As opções de vagas no menu pessoal."""

    return [Opcao("Vagas abertas", lambda: vagas_abertas(empresa)),
            Opcao("Candidatar-me a uma vaga",
                  lambda: candidatar(empresa, funcionario)),
            Opcao("Minhas candidaturas",
                  lambda: minhas_candidaturas(empresa, funcionario)),
            Opcao("Desistir de uma candidatura",
                  lambda: desistir(empresa, funcionario))]
