"""O menu que todo funcionário vê: os próprios dados e o histórico."""

from collections.abc import Callable

from rh.excecoes import FuncionarioNaoEncontrado
from rh.organizacao.empresa import Empresa
from rh.pessoas.evento_historico import EventoHistorico
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor
from rh.validacao import validar_email, validar_telefone

from interface import entrada, tela
from interface.menu import Opcao, rodar_menu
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
        print(f"  {evento}")
        print(f"      registrado em {evento.momento_do_registro()} "
              f"por {autor(evento, empresa)}")
    if not eventos:
        print("  (nenhum registro)")


def mostrar_ficha(funcionario: Funcionario, empresa: Empresa | None = None):
    """Mostra o resumo e o histórico do funcionário."""

    print(funcionario.resumo())
    print(resumo_ferias(funcionario))
    print(resumo_ponto(funcionario))
    print(resumo_afastamentos(funcionario))
    print(resumo_beneficios(funcionario))
    tela.secao("Histórico")
    mostrar_eventos(funcionario.historico(), empresa)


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


def menu_equipe(gestor: Gestor, empresa: Empresa | None = None,
                salvar: Callable[[], None] | None = None):
    """O submenu do gestor: a equipe, as férias, as faltas e o
    desempenho dela."""

    rodar_menu("Minha equipe", [
        Opcao("Ver minha equipe", lambda: mostrar_equipe(gestor)),
        Opcao("Decidir férias da equipe", lambda: decidir_ferias(gestor)),
        Opcao("Justificar falta da equipe",
              lambda: justificar_falta(gestor)),
        *opcoes_de_lider(gestor, empresa),
        *(opcoes_de_gestor(empresa, gestor) if empresa else []),
    ], depois=salvar)


def opcoes_do_funcionario(usuario: Funcionario, avisos: list | None = None,
                          empresa: Empresa | None = None,
                          salvar: Callable[[], None] | None = None
                          ) -> list[Opcao]:
    """As opções do menu pessoal. O gestor ganha o submenu da equipe.

    lambda cria uma função pequena, sem nome. Aqui ela guarda o usuário
    para a função ser chamada depois, sem argumentos, pelo rodar_menu.
    """

    opcoes = [
        Opcao("Bater ponto", lambda: bater_ponto(usuario)),
        Opcao("Meu ponto e banco de horas",
              lambda: mostrar_ponto(usuario)),
        Opcao("Ver meus dados", lambda: mostrar_ficha(usuario)),
        Opcao("Estimar meu salário líquido",
              lambda: simular_liquido(usuario)),
        Opcao("Meus benefícios", lambda: mostrar_beneficios(usuario)),
        Opcao("Atualizar e-mail e telefone",
              lambda: atualizar_contato(usuario)),
        Opcao("Trocar senha", lambda: trocar_senha(usuario)),
        Opcao("Minhas férias", lambda: mostrar_ferias(usuario)),
        Opcao("Pedir férias", lambda: pedir_ferias(usuario)),
        Opcao("Cancelar um pedido de férias",
              lambda: cancelar_ferias(usuario)),
        Opcao("Enviar atestado", lambda: enviar_atestado(usuario)),
        Opcao("Meus atestados e afastamentos",
              lambda: mostrar_afastamentos(usuario)),
        Opcao("Meu desempenho",
              lambda: mostrar_desempenho(usuario, empresa)),
    ]
    if empresa is not None:
        opcoes.insert(3, Opcao("Meus holerites",
                               lambda: meus_holerites(empresa, usuario)))
        # Com a empresa, o desempenho vira um submenu junto das vagas.
        opcoes[-1] = Opcao(
            "Desempenho e vagas",
            lambda: rodar_menu("Desempenho e vagas", [
                Opcao("Meu desempenho",
                      lambda: mostrar_desempenho(usuario, empresa)),
                *opcoes_de_vagas(empresa, usuario)], depois=salvar),
            submenu=True)
    # O RH mostra os avisos no menu principal; aqui, só se vierem.
    if avisos is not None:
        opcoes.insert(0, Opcao(texto_da_opcao(avisos),
                               lambda: mostrar_avisos(avisos)))
    if isinstance(usuario, Gestor):
        opcoes.append(Opcao("Minha equipe",
                            lambda: menu_equipe(usuario, empresa, salvar),
                            submenu=True))
    return opcoes


def menu_funcionario(usuario: Funcionario, salvar: Callable[[], None],
                     avisos: list | None = None,
                     empresa: Empresa | None = None):
    """O menu pessoal de qualquer funcionário."""

    rodar_menu(f"{usuario.nome} · {usuario.papel()}",
               opcoes_do_funcionario(usuario, avisos or [], empresa,
                                     salvar),
               "Sair", salvar)
