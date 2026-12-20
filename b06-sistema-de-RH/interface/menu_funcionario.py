"""O menu que todo funcionário vê: os próprios dados e o histórico."""

from collections.abc import Callable

from rh.excecoes import FuncionarioNaoEncontrado
from rh.formatacao import formatar_cpf, formatar_dia, formatar_moeda
from rh.organizacao.empresa import Empresa
from rh.pessoas.evento_historico import EventoHistorico
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor
from rh.validacao import validar_email, validar_telefone

from interface import entrada, tela
from interface.documentos import declaracao_de_vinculo
from interface.estilo import pintar
from interface.menu import Item, Opcao, Secao, rodar_menu
from interface.menu_afastamentos import (enviar_atestado,
                                         mostrar_afastamentos,
                                         resumo_afastamentos)
from interface.menu_avisos import mostrar_avisos, texto_da_opcao
from interface.menu_beneficios import mostrar_beneficios, resumo_beneficios
from interface.menu_desempenho import mostrar_desempenho, opcoes_de_lider
from interface.menu_recrutamento import opcoes_de_gestor, opcoes_de_vagas
from interface.menu_ferias import (cancelar_ferias, decidir_ferias,
                                   mostrar_ferias, pedir_ferias,
                                   resumo_ferias)
from interface.menu_folha import meus_holerites, simular_liquido
from interface.menu_ponto import (bater_ponto, justificar_falta,
                                  mostrar_ponto, resumo_ponto)


def autor(evento: EventoHistorico, empresa: Empresa | None = None) -> str:
    """Quem fez a mudança: 'Davi Melo (matr. 2)', 'matr. 2' ou 'sistema'.

    Sem a empresa, não dá para achar o nome, e fica só a matrícula.
    """

    if evento.registrado_por is None:
        return "sistema"
    if empresa is not None:
        try:
            pessoa = empresa.buscar_por_matricula(evento.registrado_por)
            return f"{pessoa.nome} (matr. {pessoa.matricula})"
        except FuncionarioNaoEncontrado:
            pass
    return f"matr. {evento.registrado_por}"


def mostrar_eventos(eventos: list[EventoHistorico],
                    empresa: Empresa | None = None):
    """Mostra eventos com o momento do registro e quem fez."""

    for evento in eventos:
        tela.evento(evento.tipo.value, f"{evento.data:%d/%m/%Y}", [
            (evento.descricao, ()),
            (f"Registrado em {evento.momento_do_registro()} por "
             f"{autor(evento, empresa)}", ("fraco",)),
        ])
        tela.texto()
    if not eventos:
        tela.texto(pintar("(nenhum registro)", "fraco"))


def mostrar_ficha(funcionario: Funcionario, empresa: Empresa | None = None):
    """Mostra o resumo e o histórico do funcionário."""

    situacao = ("ativo" if funcionario.ativo else
                f"desligado em {funcionario.data_desligamento:%d/%m/%Y}")
    tela.secao(funcionario.nome)
    tela.ficha([
        ("Matrícula", f"{funcionario.matricula} ({situacao})"),
        ("Papel", funcionario.papel()),
        ("CPF", formatar_cpf(funcionario.cpf)),
        ("Cargo", funcionario.cargo.nome),
        ("Setor", funcionario.setor.nome),
        ("Salário", formatar_moeda(funcionario.salario)),
        ("Vínculo", str(funcionario.vinculo)),
        ("Admissão", f"{funcionario.data_admissao:%d/%m/%Y}"),
        ("E-mail", funcionario.email or "-"),
        ("Telefone", funcionario.telefone or "-"),
    ])
    tela.secao("Situação")
    # Cada resumo é 'Assunto: detalhe'. partition separa no primeiro
    # ': ' e devolve três partes: antes, o separador e depois.
    tela.ficha([(antes, depois) for antes, _, depois in (
        resumo(funcionario).partition(": ")
        for resumo in (resumo_ferias, resumo_ponto, resumo_afastamentos,
                       resumo_beneficios))])
    tela.secao("Histórico")
    mostrar_eventos(funcionario.historico(), empresa)


def atualizar_contato(funcionario: Funcionario):
    """Pergunta o novo e-mail e o novo telefone (Enter mantém)."""

    tela.texto(f"E-mail atual: {funcionario.email or '-'}")
    tela.texto(f"Telefone atual: {funcionario.telefone or '-'}")
    tela.texto("Deixe em branco para manter o que já está.\n")
    email = entrada.ler_validado("Novo e-mail", validar_email,
                                 obrigatorio=False)
    telefone = entrada.ler_validado("Novo telefone", validar_telefone,
                                    obrigatorio=False)
    funcionario.atualizar_contato(email, telefone)
    tela.sucesso("Contato atualizado.")


def trocar_senha(funcionario: Funcionario):
    """Pede a senha atual e a nova, duas vezes."""

    atual = entrada.ler_senha("Senha atual")
    nova = entrada.ler_senha("Senha nova")
    if entrada.ler_senha("Repita a senha nova") != nova:
        tela.erro("As duas senhas novas não são iguais.")
        return
    funcionario.definir_senha(nova, atual)
    tela.sucesso("Senha trocada.")


def mostrar_equipe(gestor: Gestor):
    """Mostra a equipe do setor que o gestor gerencia."""

    if gestor.setor_gerido is None:
        tela.erro("Você ainda não gerencia nenhum setor.")
        return
    tela.secao(f"Equipe do setor {gestor.setor_gerido.nome}")
    linhas = [[str(f.matricula), f.nome, f.cargo.nome]
              for f in gestor.consultar_equipe()]
    tela.tabela([("Matr.", 5), ("Nome", 26), ("Cargo", 22)], linhas)


def menu_equipe(gestor: Gestor, empresa: Empresa | None = None,
                salvar: Callable[[], None] | None = None):
    """O submenu do gestor: a equipe, as férias, as faltas e o
    desempenho dela."""

    rodar_menu("Minha equipe", [
        Secao("Equipe"),
        Opcao("Ver minha equipe", lambda: mostrar_equipe(gestor)),
        Opcao("Decidir férias da equipe", lambda: decidir_ferias(gestor)),
        Opcao("Justificar falta da equipe",
              lambda: justificar_falta(gestor)),
        Secao("Desempenho"),
        *opcoes_de_lider(gestor, empresa),
        *([Secao("Vagas"), *opcoes_de_gestor(empresa, gestor)]
          if empresa else []),
    ], depois=salvar)


def subtitulo_do_dia(empresa: Empresa) -> str:
    """'Cariri Tecnologia Ltda    qui 17/12/2026'."""

    return f"{empresa.nome}    {formatar_dia(entrada.hoje(), True)}"


def submenu(titulo: str, opcoes: list[Item],
            salvar: Callable[[], None] | None = None) -> Opcao:
    """Uma opção que abre um menu com as opções dadas."""

    return Opcao(titulo, lambda: rodar_menu(titulo, opcoes, depois=salvar),
                 submenu=True)


def opcoes_do_funcionario(usuario: Funcionario, avisos: list | None = None,
                          empresa: Empresa | None = None,
                          salvar: Callable[[], None] | None = None
                          ) -> list[Item]:
    """As opções do menu pessoal, agrupadas por assunto.

    Bater ponto fica em primeiro e fora dos grupos, porque é o que se
    faz todo dia. O gestor ganha o submenu da equipe.

    lambda cria uma função pequena, sem nome. Aqui ela guarda o usuário
    para a função ser chamada depois, sem argumentos, pelo rodar_menu.
    """

    salario = [Opcao("Estimar meu salário líquido",
                     lambda: simular_liquido(usuario)),
               Opcao("Meus benefícios", lambda: mostrar_beneficios(usuario))]
    desempenho = [Opcao("Meu desempenho",
                        lambda: mostrar_desempenho(usuario, empresa))]
    if empresa is not None:
        salario.insert(0, Opcao("Meus holerites",
                                lambda: meus_holerites(empresa, usuario)))
        desempenho += [Secao("Vagas"), *opcoes_de_vagas(empresa, usuario)]

    opcoes = [
        Secao("Dia a dia"),
        Opcao("Bater ponto", lambda: bater_ponto(usuario)),
        Opcao("Meu ponto e banco de horas",
              lambda: mostrar_ponto(usuario)),
        Secao("Pedidos"),
        submenu("Férias", [
            Opcao("Minhas férias", lambda: mostrar_ferias(usuario)),
            Opcao("Pedir férias", lambda: pedir_ferias(usuario)),
            Opcao("Cancelar um pedido de férias",
                  lambda: cancelar_ferias(usuario))], salvar),
        submenu("Atestados e afastamentos", [
            Opcao("Enviar atestado", lambda: enviar_atestado(usuario)),
            Opcao("Meus atestados e afastamentos",
                  lambda: mostrar_afastamentos(usuario))], salvar),
        Secao("Salário e carreira"),
        submenu("Salário e benefícios", salario, salvar),
        submenu("Desempenho e vagas" if empresa else "Desempenho",
                desempenho, salvar),
        Secao("Conta"),
        submenu("Meus dados", [
            Opcao("Ver meus dados e o histórico",
                  lambda: mostrar_ficha(usuario)),
            Opcao("Atualizar e-mail e telefone",
                  lambda: atualizar_contato(usuario)),
            Opcao("Trocar senha", lambda: trocar_senha(usuario)),
            *([Opcao("Declaração de vínculo (PDF)",
                     lambda: declaracao_de_vinculo(usuario, empresa))]
              if empresa is not None else [])], salvar),
    ]
    # O RH mostra os avisos no menu principal; aqui, só se vierem.
    if avisos is not None:
        opcoes.insert(0, Opcao(texto_da_opcao(avisos),
                               lambda: mostrar_avisos(avisos, usuario)))
    if isinstance(usuario, Gestor):
        opcoes.append(Secao("Gestão"))
        opcoes.append(Opcao("Minha equipe",
                            lambda: menu_equipe(usuario, empresa, salvar),
                            submenu=True))
    return opcoes


def menu_funcionario(usuario: Funcionario, salvar: Callable[[], None],
                     avisos: list | None = None,
                     empresa: Empresa | None = None):
    """O menu pessoal de qualquer funcionário."""

    rodar_menu(f"{usuario.nome}, {usuario.papel()}",
               opcoes_do_funcionario(usuario, avisos or [], empresa,
                                     salvar),
               "Sair", salvar,
               subtitulo_do_dia(empresa) if empresa else None,
               rotulo="Início")
