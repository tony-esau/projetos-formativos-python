"""O menu que todo funcionário vê: os próprios dados e o histórico."""

from collections.abc import Callable

from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor
from rh.validacao import validar_email, validar_telefone

from interface import entrada, tela
from interface.menu import Opcao, rodar_menu


def mostrar_historico(funcionario: Funcionario):
    """Mostra o histórico do funcionário, um evento por linha."""

    tela.secao("Histórico")
    for evento in funcionario.historico():
        print(f"  {evento}")


def mostrar_ficha(funcionario: Funcionario):
    """Mostra o resumo e o histórico do funcionário."""

    print(funcionario.resumo())
    mostrar_historico(funcionario)


def atualizar_contato(funcionario: Funcionario):
    """Pergunta o novo e-mail e o novo telefone (Enter mantém)."""

    print(f"E-mail atual: {funcionario.email or '-'}")
    print(f"Telefone atual: {funcionario.telefone or '-'}")
    print("Deixe em branco para manter o que já está.\n")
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


def opcoes_do_funcionario(usuario: Funcionario) -> list[Opcao]:
    """As opções do menu pessoal. O gestor ganha uma a mais.

    lambda cria uma função pequena, sem nome. Aqui ela guarda o usuário
    para a função ser chamada depois, sem argumentos, pelo rodar_menu.
    """

    opcoes = [
        Opcao("Ver meus dados", lambda: mostrar_ficha(usuario)),
        Opcao("Atualizar e-mail e telefone",
              lambda: atualizar_contato(usuario)),
        Opcao("Trocar senha", lambda: trocar_senha(usuario)),
    ]
    if isinstance(usuario, Gestor):
        opcoes.append(Opcao("Ver minha equipe",
                            lambda: mostrar_equipe(usuario)))
    return opcoes


def menu_funcionario(usuario: Funcionario, salvar: Callable[[], None]):
    """O menu pessoal de qualquer funcionário."""

    rodar_menu(f"{usuario.nome} · {usuario.papel()}",
               opcoes_do_funcionario(usuario), "Sair", salvar)