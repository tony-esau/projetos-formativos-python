"""O desenho da tela: cabeçalho, seções, mensagens, tabelas e caixas.

Tudo o que o programa mostra passa por aqui, então o visual fica igual
em todas as telas. A largura acompanha a janela do terminal, entre um
mínimo e um máximo, para nada ficar espremido nem espalhado demais.
"""

import os
import re
import shutil
import textwrap
from itertools import groupby

from interface.estilo import (ANSI, ajustar, pintar, simbolo, unicode_ligado,
                              visivel)

NOME_DO_SISTEMA = "SISTEMA DE RH"
LARGURA_MINIMA = 64
LARGURA_MAXIMA = 100
MARGEM = "  "

# Um texto que é número, dinheiro, percentual ou horas fica alinhado à
# direita nas tabelas, como numa planilha.
NUMERO = re.compile(r"^[+-]?\s*(R\$\s*)?[\d.,]+\s*%?$|^[+-]?\d+h\d{2}$")

# O logotipo em letras de bloco, com sombra (o estilo "ANSI Shadow"
# do programa figlet), e a versão só com ASCII para terminais simples.
LOGO = (
    "██████╗ ██╗  ██╗",
    "██╔══██╗██║  ██║",
    "██████╔╝███████║",
    "██╔══██╗██╔══██║",
    "██║  ██║██║  ██║",
    "╚═╝  ╚═╝╚═╝  ╚═╝",
)
LOGO_ASCII = (
    " ____   _   _ ",
    "|  _ \\ | | | |",
    "| |_) || |_| |",
    "|  _ < |  _  |",
    "| | \\ \\| | | |",
    "|_|  \\_\\_| |_|",
)


def largura() -> int:
    """A largura útil: a da janela, entre o mínimo e o máximo."""

    colunas = shutil.get_terminal_size((80, 24)).columns
    return max(LARGURA_MINIMA, min(LARGURA_MAXIMA, colunas - 2))


def limpar():
    """Limpa o terminal (cls no Windows, clear no Linux e no macOS)."""

    os.system("cls" if os.name == "nt" else "clear")


def linha(tipo: str = "h", *estilos: str):
    """Uma linha de um lado ao outro: simples (h) ou dupla (hh)."""

    print(pintar(simbolo(tipo) * largura(), *(estilos or ("fraco",))))


def entre(esquerda: str, direita: str, total: int) -> str:
    """Os dois textos nas pontas de uma linha de tamanho total."""

    espaco = max(total - visivel(esquerda) - visivel(direita), 1)
    return esquerda + " " * espaco + direita


# ---------------- cabeçalhos ----------------
def cabecalho(titulo: str, subtitulo: str | None = None):
    """A barra do sistema, com o subtítulo à direita, e o título.

     ■ SISTEMA DE RH          Cariri Tecnologia Ltda    qui 17/12/2026
    ══════════════════════════════════════════════════════════════════
      Carla Lima, Gerente de RH
    ──────────────────────────────────────────────────────────────────
    """

    total = largura()
    marca = pintar(simbolo("marca"), "ciano")
    nome = pintar(NOME_DO_SISTEMA, "negrito", "ciano")
    direita = pintar(subtitulo, "fraco") if subtitulo else ""
    print(entre(f" {marca} {nome}", direita, total))
    linha("hh", "ciano")
    print(MARGEM + pintar(ajustar(titulo, total - 2), "negrito"))
    linha()


def secao(titulo: str):
    """Um subtítulo, com um traço até a margem direita.

      FÉRIAS ───────────────────────────────────────────────
    """

    texto = titulo.upper()
    traco = simbolo("h") * max(largura() - visivel(texto) - 3, 3)
    print(f"\n{MARGEM}{pintar(texto, 'negrito', 'ciano')} "
          f"{pintar(traco, 'fraco')}")


def texto(mensagem: str = ""):
    """Um texto com a margem da esquerda, linha por linha.

    É o print() das telas: assim, tudo fica alinhado na mesma margem.
    Um texto vazio vira uma linha em branco.
    """

    limite = largura() - len(MARGEM)
    for parte in str(mensagem).split("\n"):
        # Só quebra texto sem cor: os códigos de cor atrapalhariam a
        # conta de onde quebrar.
        if visivel(parte) > limite and not ANSI.search(parte):
            recuo = " " * (len(parte) - len(parte.lstrip()))
            for pedaco in textwrap.wrap(parte, limite,
                                        subsequent_indent=recuo + "  "):
                print(MARGEM + pedaco)
        else:
            print(MARGEM + parte if parte else "")


RECUO = "    "


def evento(titulo: str, data: str, linhas: list[tuple[str, tuple]]):
    """Um acontecimento: o título e a data numa linha; embaixo, com
    recuo, o que aconteceu.

      • Admissão                                         17/02/2025
            Admissão como Desenvolvedor no setor TI
            Registrado em 17/12/2026 às 14:01:34 por Davi Melo
    """

    marca = pintar(simbolo("info"), "ciano")
    total = largura() - len(MARGEM)
    print(MARGEM + entre(f"{marca} {pintar(titulo, 'negrito')}",
                         pintar(data, "fraco"), total))
    limite = total - len(RECUO) - 2
    for texto_, estilo in linhas:
        for pedaco in textwrap.wrap(texto_, limite) or [""]:
            print(f"{MARGEM}  {RECUO}{pintar(pedaco, *estilo)}")


def item(marca: str, mensagem: str, estilo: tuple[str, ...] = ()):
    """Uma linha com um símbolo na frente; se for longa, as linhas
    seguintes começam embaixo do texto, e não do símbolo.

      ! Elias Nunes: a meta "Documentar a API" venceu em 12/12/2026 e
        ainda não foi concluída
    """

    limite = largura() - len(MARGEM) - visivel(marca) - 1
    # Uma mensagem pode ter várias linhas: cada uma é quebrada à parte.
    linhas = [pedaco for parte in mensagem.split("\n")
              for pedaco in (textwrap.wrap(parte, limite) or [""])] or [""]
    print(f"{MARGEM}{marca} {pintar(linhas[0], *estilo)}")
    recuo = " " * (visivel(marca) + 1)
    for resto in linhas[1:]:
        print(f"{MARGEM}{recuo}{pintar(resto, *estilo)}")


def caminho(texto: str):
    """Um caminho de arquivo numa linha só, sem quebrar.

    O textwrap quebraria um caminho comprido nos hífens e nas barras, e
    aí ele não daria mais para copiar e colar. Se for maior que a
    tela, o próprio terminal continua na linha de baixo.
    """

    print(f"{MARGEM}{RECUO}{texto}")


# ---------------- mensagens ----------------
def sucesso(mensagem: str):
    """Deu certo."""

    print()
    item(pintar(simbolo("ok"), "negrito", "verde"), mensagem)


def erro(mensagem: str):
    """Deu errado: o que houve e, se der, o que fazer."""

    print()
    item(pintar(simbolo("erro"), "negrito", "vermelho"), mensagem,
         ("vermelho",))


def aviso(mensagem: str):
    """Atenção antes de seguir."""

    print()
    item(pintar(simbolo("aviso"), "negrito", "amarelo"), mensagem,
         ("amarelo",))


def info(mensagem: str):
    """Uma informação de apoio, mais discreta."""

    item(pintar(simbolo("info"), "ciano"), mensagem)


# ---------------- blocos ----------------
def ficha(pares: list[tuple[str, str]]):
    """Rótulos e valores alinhados, como num formulário.

      Nome       Carla Lima
      Cargo      Gerente de RH
    """

    if not pares:
        return
    tamanho = max(visivel(rotulo) for rotulo, _ in pares)
    for rotulo, valor in pares:
        print(f"{MARGEM}{pintar(ajustar(rotulo, tamanho), 'ciano')}   "
              f"{valor}")


def caixa(linhas: list[str], titulo: str | None = None,
          cor: str = "ciano", largura_total: int | None = None):
    """Um texto dentro de uma moldura, com título opcional.

      ┌─ Título ────────────────────┐
      │ texto                       │
      └─────────────────────────────┘
    """

    total = largura_total or largura() - len(MARGEM)
    dentro = total - 4
    h, v = simbolo("h"), simbolo("v")
    if titulo:
        rotulo = f" {titulo} "
        topo = (pintar(simbolo("cse") + h, cor)
                + pintar(rotulo, "negrito", cor)
                + pintar(h * (total - visivel(rotulo) - 3)
                         + simbolo("csd"), cor))
    else:
        topo = pintar(simbolo("cse") + h * (total - 2) + simbolo("csd"),
                      cor)
    print(MARGEM + topo)
    for texto in linhas:
        print(f"{MARGEM}{pintar(v, cor)} {ajustar(texto, dentro)} "
              f"{pintar(v, cor)}")
    print(MARGEM + pintar(simbolo("cie") + h * (total - 2)
                          + simbolo("cid"), cor))


def _pintar_logo(parte: str) -> str:
    """Pinta os blocos em ciano forte e a sombra em ciano fraco.

    groupby junta os caracteres seguidos do mesmo tipo: assim, cada
    trecho recebe a cor de uma vez, e não letra por letra.
    """

    trechos = []
    for e_bloco, grupo in groupby(parte, key=lambda c: c == "█"):
        texto = "".join(grupo)
        trechos.append(pintar(texto, "negrito", "ciano") if e_bloco
                       else pintar(texto, "fraco", "ciano"))
    return "".join(trechos)


def tela_inicial(linhas_extras: tuple[str, ...] = ()):
    """A tela de abertura: o logotipo, o nome do sistema e as linhas
    extras (a empresa e a data, por exemplo)."""

    total = min(largura() - len(MARGEM), 76)
    logo = ([_pintar_logo(parte) for parte in LOGO] if unicode_ligado()
            else [pintar(parte, "negrito", "ciano") for parte in LOGO_ASCII])
    texto = [pintar(NOME_DO_SISTEMA, "negrito"),
             pintar("Recursos humanos no terminal", "fraco"), "",
             *linhas_extras]
    texto += [""] * (len(logo) - len(texto))
    corpo = [""] + [f"  {parte_logo}     {parte_texto}"
                    for parte_logo, parte_texto in zip(logo, texto)] + [""]
    print()
    caixa(corpo, largura_total=total)


# ---------------- tabelas ----------------
def _alinhamentos(textos: list[list[str]], quantidade: int) -> list[str]:
    """'>' para as colunas só de números, '<' para as outras."""

    resultado = []
    for i in range(quantidade):
        valores = [valores_[i] for valores_ in textos
                   if i < len(valores_) and valores_[i] not in ("", "-")]
        numerica = bool(valores) and all(NUMERO.match(v) for v in valores)
        resultado.append(">" if numerica else "<")
    return resultado


def _caber(larguras: list[int], minimos: list[int], numericas: list[bool],
           limite: int) -> list[int]:
    """Estreita as colunas até a tabela caber na tela, por etapas:

    1. as colunas de texto mais largas, até 12 caracteres;
    2. os títulos compridos das colunas de números, até 5;
    3. as colunas de texto, até 8;
    4. qualquer coluna, até o mínimo dela.

    Um número nunca é cortado: um valor cortado seria um valor errado.
    """

    larguras = list(larguras)

    def sobra() -> int:
        """Quanto passa do limite. Cada coluna gasta 3 a mais: a borda e
        dois espaços."""

        return sum(larguras) + 3 * len(larguras) + 1 - limite

    etapas = (
        [max(m, 12) if not n else w for w, m, n
         in zip(larguras, minimos, numericas)],
        [max(m, 5) if n else w for w, m, n
         in zip(larguras, minimos, numericas)],
        [max(m, 8) if not n else max(m, 5) for m, n
         in zip(minimos, numericas)],
        minimos,
    )
    for piso in etapas:
        while sobra() > 0:
            folgas = [w - p for w, p in zip(larguras, piso)]
            maior = folgas.index(max(folgas))
            if folgas[maior] <= 0:
                break
            larguras[maior] -= 1
    return larguras


def tabela(colunas: list[tuple[str, int]], linhas: list[list[str]]):
    """Uma tabela com moldura. Números ficam alinhados à direita.

    colunas: pares (título, largura máxima). A coluna fica só do
    tamanho que o conteúdo precisa, e a tabela inteira encolhe se não
    couber na janela. Textos longos demais terminam em reticências.
    """

    titulos = [t for t, _ in colunas]
    textos = [[str(c) for c in valores] for valores in linhas]
    # Numa coluna só de dinheiro, o "R$ " de cada valor sai, e uma nota
    # embaixo avisa a moeda: sobra espaço para os números.
    sem_moeda = False
    for i in range(len(colunas)):
        valores = [linha_[i] for linha_ in textos
                   if i < len(linha_) and linha_[i]]
        if valores and all(v.startswith("R$ ") for v in valores):
            sem_moeda = True
            for linha_ in textos:
                if i < len(linha_) and linha_[i]:
                    linha_[i] = linha_[i][3:]
    larguras = []
    for i, (titulo, maximo) in enumerate(colunas):
        conteudo = [visivel(valores[i]) for valores in textos
                    if i < len(valores)]
        larguras.append(max(visivel(titulo),
                            min(maximo, max(conteudo, default=0))))
    alinhar = _alinhamentos(textos, len(colunas))
    minimos = [max([visivel(linha_[i]) for linha_ in textos
                    if i < len(linha_)], default=4) if a == ">" else 4
               for i, a in enumerate(alinhar)]
    larguras = _caber(larguras, minimos, [a == ">" for a in alinhar],
                      largura() - len(MARGEM))
    if not textos:
        # A mensagem de tabela vazia precisa caber inteira.
        vazio = len("(nada para mostrar)")
        interno = sum(larguras) + 3 * (len(larguras) - 1)
        larguras[-1] += max(vazio - interno, 0)
    h, v = simbolo("h"), simbolo("v")

    def borda(esquerda: str, meio: str, direita: str) -> str:
        """Uma linha de moldura."""

        return MARGEM + pintar(
            esquerda + meio.join(h * (w + 2) for w in larguras) + direita,
            "fraco")

    def celulas(valores: list[str], *estilos: str) -> str:
        """Uma linha de conteúdo."""

        separador = f" {pintar(v, 'fraco')} "
        partes = [pintar(ajustar(texto, w, a), *estilos)
                  for texto, w, a in zip(valores, larguras, alinhar)]
        return (f"{MARGEM}{pintar(v, 'fraco')} {separador.join(partes)} "
                f"{pintar(v, 'fraco')}")

    print(borda(simbolo("cse"), simbolo("tc"), simbolo("csd")))
    print(celulas(titulos, "negrito", "ciano"))
    print(borda(simbolo("te"), simbolo("x"), simbolo("td")))
    for valores in textos:
        valores = valores + [""] * (len(colunas) - len(valores))
        # A linha de total ganha um traço antes e fica em negrito.
        if valores[0] in ("Total", "Totais"):
            print(borda(simbolo("te"), simbolo("x"), simbolo("td")))
            print(celulas(valores, "negrito"))
        else:
            print(celulas(valores))
    if not textos:
        interno = sum(larguras) + 3 * (len(larguras) - 1)
        print(f"{MARGEM}{pintar(v, 'fraco')} "
              f"{pintar(ajustar('(nada para mostrar)', interno), 'fraco')}"
              f" {pintar(v, 'fraco')}")
    print(borda(simbolo("cie"), simbolo("tb"), simbolo("cid")))
    if sem_moeda:
        print(MARGEM + pintar("Valores em reais (R$).", "fraco"))
