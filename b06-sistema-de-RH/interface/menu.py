"""O laço genérico de menu, usado por todos os menus do sistema."""

from collections.abc import Callable
from dataclasses import dataclass

from rh.excecoes import ErroRH

from interface import entrada, tela


@dataclass
class Opcao:
    """Uma opção de menu: o texto mostrado e a função chamada.

    submenu=True indica que a função abre outro menu. Nesse caso, a
    tela não é limpa antes nem pausada depois, porque o submenu cuida
    da própria tela.
    """

    texto: str
    acao: Callable[[], None]
    submenu: bool = False


def rodar_menu(titulo: str, opcoes: list[Opcao], sair: str = "Voltar",
               depois: Callable[[], None] | None = None):
    """Mostra as opções até o usuário escolher 0 (voltar ou sair).

    Cada ação roda dentro de um try: um erro de regra do sistema
    (ErroRH) vira uma mensagem na tela, e o menu continua. Se a ação
    deu certo, a função depois é chamada (o sistema usa para salvar).
    """

    while True:
        tela.limpar()
        tela.cabecalho(titulo)
        for numero, opcao in enumerate(opcoes, start=1):
            print(f"  {numero}. {opcao.texto}")
        print(f"  0. {sair}")
        numero = entrada.ler_inteiro("\nOpção", 0, len(opcoes))
        if numero == 0:
            return
        opcao = opcoes[numero - 1]
        if opcao.submenu:
            opcao.acao()
            continue
        tela.limpar()
        tela.cabecalho(opcao.texto)
        try:
            opcao.acao()
        except ErroRH as e:
            tela.erro(str(e))
        else:
            if depois is not None:
                depois()
        entrada.pausar()
