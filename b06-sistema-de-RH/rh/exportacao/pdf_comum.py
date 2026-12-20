"""O que todos os PDFs do sistema têm em comum: cores, estilos de
texto, a faixa do cabeçalho e o rodapé.

Os PDFs são montados com o reportlab, em duas camadas. O conteúdo
(parágrafos e tabelas) é uma lista de "flowables", que o reportlab
distribui pelas páginas sozinho. O cabeçalho e o rodapé são desenhados
direto na página, por uma função chamada a cada página nova.
"""

from datetime import datetime
from functools import partial
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate

AZUL = colors.HexColor("#2F4A6D")
CIANO = colors.HexColor("#3FA7B5")
CINZA_CLARO = colors.HexColor("#F2F4F7")
CINZA_BORDA = colors.HexColor("#C9CED6")
CINZA = colors.HexColor("#6B7785")
TEXTO = colors.HexColor("#1F2933")

LARGURA, ALTURA = A4
MARGEM = 18 * mm
ALTURA_DA_FAIXA = 24 * mm
UTIL = LARGURA - 2 * MARGEM

# Os estilos de texto, num dicionário para os módulos usarem pelo nome.
_BASE = ParagraphStyle("base", fontName="Helvetica", fontSize=10,
                       leading=14, textColor=TEXTO)
ESTILOS = {
    "normal": _BASE,
    "rotulo": ParagraphStyle("rotulo", parent=_BASE, fontSize=7,
                             leading=9, textColor=CINZA),
    "valor": ParagraphStyle("valor", parent=_BASE,
                            fontName="Helvetica-Bold"),
    "titulo": ParagraphStyle("titulo", parent=_BASE, fontSize=16,
                             leading=20, fontName="Helvetica-Bold",
                             textColor=AZUL),
    "subtitulo": ParagraphStyle("subtitulo", parent=_BASE, fontSize=9,
                                textColor=CINZA),
    "direita": ParagraphStyle("direita", parent=_BASE, alignment=TA_RIGHT),
    "rotulo_direita": ParagraphStyle("rotulo_direita", parent=_BASE,
                                     fontSize=7, leading=9, textColor=CINZA,
                                     alignment=TA_RIGHT),
    "destaque": ParagraphStyle("destaque", parent=_BASE, fontSize=20,
                               leading=24, fontName="Helvetica-Bold",
                               textColor=AZUL, alignment=TA_RIGHT),
    "centro": ParagraphStyle("centro", parent=_BASE, alignment=TA_CENTER),
    "corpo": ParagraphStyle("corpo", parent=_BASE, fontSize=12,
                            leading=21, alignment=TA_JUSTIFY,
                            firstLineIndent=12 * mm),
    "nota": ParagraphStyle("nota", parent=_BASE, fontSize=8, leading=11,
                           textColor=CINZA),
}


def _desenhar_pagina(canvas, documento, empresa: str, titulo: str,
                     agora: datetime):
    """A faixa azul com a empresa e o tipo de documento, e o rodapé."""

    canvas.saveState()
    # A faixa do topo, de um lado ao outro, com um filete ciano embaixo.
    canvas.setFillColor(AZUL)
    canvas.rect(0, ALTURA - ALTURA_DA_FAIXA, LARGURA, ALTURA_DA_FAIXA,
                stroke=0, fill=1)
    canvas.setFillColor(CIANO)
    canvas.rect(0, ALTURA - ALTURA_DA_FAIXA - 1.2 * mm, LARGURA, 1.2 * mm,
                stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 14)
    canvas.drawString(MARGEM, ALTURA - 13 * mm, empresa)
    canvas.setFont("Helvetica", 9)
    canvas.drawString(MARGEM, ALTURA - 18.5 * mm,
                      "Departamento de Recursos Humanos")
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawRightString(LARGURA - MARGEM, ALTURA - 13 * mm,
                           titulo.upper())

    # O rodapé: uma linha fina, a data de geração e o número da página.
    canvas.setStrokeColor(CINZA_BORDA)
    canvas.setLineWidth(0.5)
    canvas.line(MARGEM, 14 * mm, LARGURA - MARGEM, 14 * mm)
    canvas.setFillColor(CINZA)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(MARGEM, 10 * mm,
                      f"Gerado pelo Sistema de RH em {agora:%d/%m/%Y} "
                      f"às {agora:%H:%M}")
    canvas.drawRightString(LARGURA - MARGEM, 10 * mm,
                           f"Página {documento.page}")
    canvas.restoreState()


def montar_pdf(caminho: Path, empresa: str, titulo: str, conteudo: list,
               agora: datetime | None = None) -> Path:
    """Gera o PDF com o conteúdo, a faixa e o rodapé em cada página.

    partial() "congela" os argumentos extras da função de desenho: o
    reportlab chama a função só com (canvas, documento).
    """

    agora = agora or datetime.now()
    documento = SimpleDocTemplate(
        str(caminho), pagesize=A4, title=titulo, author=empresa,
        leftMargin=MARGEM, rightMargin=MARGEM,
        topMargin=ALTURA_DA_FAIXA + 12 * mm, bottomMargin=22 * mm)
    desenhar = partial(_desenhar_pagina, empresa=empresa, titulo=titulo,
                       agora=agora)
    documento.build(conteudo, onFirstPage=desenhar, onLaterPages=desenhar)
    return Path(caminho)
