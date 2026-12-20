"""O laço genérico de menu, usado por todos os menus do sistema."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from rh.excecoes import ErroRH

from interface import entrada, tela
from interface.estilo import pintar, simbolo

# Um contador no fim do texto, como em "Avisos (7)", ganha destaque.
CONTADOR = re.compile(r"^(.*) \((\d+)\)$")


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


@dataclass
class Secao:
    """Um título que separa as opções em grupos. Não tem número.

    Um menu com seções é mais fácil de ler que uma lista comprida: o
    olho acha primeiro o grupo e depois a opção.
    """

    titulo: str


Item = Opcao | Secao

# O caminho até o menu de agora ("Início › Folha de pagamento") e o
# subtítulo do menu principal, que os submenus repetem. São listas no
# nível do módulo porque cada menu aberto empilha o seu nome, e o
# desempilha ao voltar.
_caminho: list[str] = []
_subtitulo: list[str | None] = []


def opcoes_de(itens: list[Item]) -> list[Opcao]:
    """Só as opções, sem as seções: são elas que recebem número."""

    return [i for i in itens if isinstance(i, Opcao)]


def destacar_contador(texto: str) -> str:
    """Destaca o contador de 'Avisos (7)' (amarelo)."""

    achado = CONTADOR.match(texto)
    if not achado:
        return texto
    return f"{achado[1]} {pintar(f'({achado[2]})', 'negrito', 'amarelo')}"


def mostrar_itens(itens: list[Item], sair: str):
    """As seções e as opções numeradas, com o número alinhado."""

    largura_numero = len(str(len(opcoes_de(itens))))
    numero = 0
    for item in itens:
        if isinstance(item, Secao):
            print(f"\n{tela.MARGEM}{pintar(item.titulo.upper(), 'fraco')}")
            continue
        numero += 1
        rotulo = pintar(f"{numero:>{largura_numero}}", "negrito", "ciano")
        print(f"{tela.MARGEM}  {rotulo}  {destacar_contador(item.texto)}")
    print()
    tela.linha()
    rotulo = pintar(f"{0:>{largura_numero}}", "negrito", "ciano")
    print(f"{tela.MARGEM}  {rotulo}  {pintar(sair, 'fraco')}")


def titulo_atual(extra: str | None = None) -> str:
    """O caminho até aqui: 'Início › Folha › Gerar a folha'."""

    partes = _caminho + ([extra] if extra else [])
    return f" {simbolo('seta')} ".join(partes)


def rodar_menu(titulo: str, itens: list[Item], sair: str = "Voltar",
               depois: Callable[[], None] | None = None,
               subtitulo: str | None = None, rotulo: str | None = None):
    """Mostra as opções até o usuário escolher 0 (voltar ou sair).

    Cada ação roda dentro de um try: um erro de regra do sistema
    (ErroRH) vira uma mensagem na tela, e o menu continua. Se a ação
    deu certo, a função depois é chamada (o sistema usa para salvar).

    rotulo é o nome deste menu no caminho (o menu principal usa
    'Início'); o título aparece só quando ele é o primeiro do caminho.
    """

    _caminho.append(rotulo or titulo)
    _subtitulo.append(subtitulo or (_subtitulo[-1] if _subtitulo else None))
    opcoes = opcoes_de(itens)
    try:
        while True:
            tela.limpar()
            cabecalho = titulo if len(_caminho) == 1 else titulo_atual()
            tela.cabecalho(cabecalho, _subtitulo[-1])
            mostrar_itens(itens, sair)
            numero = entrada.ler_inteiro("\nOpção", 0, len(opcoes))
            if numero == 0:
                return
            opcao = opcoes[numero - 1]
            if opcao.submenu:
                opcao.acao()
                continue
            executar(opcao, depois)
    finally:
        _caminho.pop()
        _subtitulo.pop()


def executar(opcao: Opcao, depois: Callable[[], None] | None):
    """Roda uma opção numa tela própria, mostra o erro, se houver, e
    espera o Enter para voltar ao menu."""

    tela.limpar()
    tela.cabecalho(titulo_atual(opcao.texto), _subtitulo[-1])
    try:
        opcao.acao()
    except ErroRH as e:
        tela.erro(str(e))
    else:
        if depois is not None:
            depois()
    entrada.pausar()
