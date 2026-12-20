"""Cores e símbolos do terminal, com um plano B para terminais simples.

As cores usam os códigos ANSI, que funcionam no Linux, no macOS e no
Windows 10 ou mais novo. Elas só são ligadas quando a saída é um
terminal de verdade: num arquivo, num teste ou com a variável NO_COLOR
(um padrão entre programas de terminal), o texto sai sem cor.

Os símbolos de moldura (─ │ ┌ ┐) são Unicode. Se o terminal não
consegue mostrá-los, o programa troca por - | e +.
"""

import os
import re
import sys

# Um código ANSI é ESC + [ + números + m. Esta expressão acha todos, para
# medir o tamanho do texto que aparece de fato na tela.
ANSI = re.compile(r"\x1b\[[0-9;]*m")

CODIGOS = {
    "negrito": "1", "fraco": "2",
    "vermelho": "31", "verde": "32", "amarelo": "33", "azul": "34",
    "magenta": "35", "ciano": "36", "branco": "37",
}

UNICODE = {
    "h": "─", "v": "│", "hh": "═",
    "cse": "┌", "csd": "┐", "cie": "└", "cid": "┘",
    "te": "├", "td": "┤", "tc": "┬", "tb": "┴", "x": "┼",
    "seta": "›", "ok": "✓", "erro": "✗", "aviso": "!", "info": "•",
    "marca": "■", "bloco": "█", "reticencias": "…",
}

ASCII = {
    "h": "-", "v": "|", "hh": "=",
    "cse": "+", "csd": "+", "cie": "+", "cid": "+",
    "te": "+", "td": "+", "tc": "+", "tb": "+", "x": "+",
    "seta": ">", "ok": "OK", "erro": "x", "aviso": "!", "info": "*",
    "marca": "#", "bloco": "#", "reticencias": "~",
}

# No Windows, o console antigo só entende os códigos ANSI depois desta
# chamada vazia, que liga o modo "terminal virtual". É um truque
# conhecido; nos outros sistemas, não precisa.
if os.name == "nt":
    os.system("")


def cores_ligadas() -> bool:
    """True se a saída de agora aceita cores.

    É conferido a cada chamada, porque os testes trocam a saída
    (sys.stdout) depois que o módulo já foi carregado.
    """

    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    saida = sys.stdout
    return hasattr(saida, "isatty") and saida.isatty()


def unicode_ligado() -> bool:
    """True se a saída consegue escrever os símbolos de moldura."""

    try:
        "".join(UNICODE.values()).encode(sys.stdout.encoding or "ascii")
    except (UnicodeEncodeError, LookupError):
        return False
    return True


def simbolo(nome: str) -> str:
    """O símbolo pelo nome, em Unicode ou no plano B em ASCII."""

    return (UNICODE if unicode_ligado() else ASCII)[nome]


def pintar(texto: str, *estilos: str) -> str:
    """O texto com as cores e os estilos pedidos (ou sem nada).

    *estilos junta quantos nomes vierem: pintar(t, "negrito", "verde").
    """

    if not estilos or not cores_ligadas():
        return texto
    codigos = ";".join(CODIGOS[e] for e in estilos)
    return f"\x1b[{codigos}m{texto}\x1b[0m"


def visivel(texto: str) -> int:
    """Quantas colunas o texto ocupa na tela, sem contar as cores."""

    return len(ANSI.sub("", texto))


def ajustar(texto: str, largura: int, alinhar: str = "<") -> str:
    """Corta ou completa o texto até a largura, sem quebrar as cores.

    alinhar é '<' (esquerda), '>' (direita) ou '^' (centro), como no
    f-string. Um texto longo demais termina em reticências.
    """

    if visivel(texto) > largura:
        texto = ANSI.sub("", texto)
        texto = texto[:max(largura - 1, 0)] + simbolo("reticencias")
    sobra = largura - visivel(texto)
    if alinhar == ">":
        return " " * sobra + texto
    if alinhar == "^":
        return " " * (sobra // 2) + texto + " " * (sobra - sobra // 2)
    return texto + " " * sobra
