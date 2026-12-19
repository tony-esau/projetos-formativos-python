"""O holerite em PDF, no jeito de um recibo de pagamento de verdade.

Um arquivo pode ter um holerite só (o da pessoa) ou todos os de uma
folha, um por página, para o RH imprimir de uma vez.
"""

from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (PageBreak, Paragraph, Spacer, Table,
                                TableStyle)

from rh.exportacao.arquivos import preparar, slug
from rh.exportacao.pdf_comum import (AZUL, CIANO, CINZA_BORDA, CINZA_CLARO,
                                     ESTILOS, UTIL, montar_pdf)
from rh.folha.folha_pagamento import FolhaDePagamento
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import TipoItem
from rh.folha.tipo_folha import TipoFolha
from rh.formatacao import formatar_cpf, formatar_moeda
from rh.organizacao.empresa import Empresa

TITULO = "Recibo de pagamento"


def nome_do_holerite(holerite: Holerite) -> str:
    """'holerite-11-2026-ana-souza.pdf' (e '-13-1' no 13º)."""

    return (f"holerite-{holerite.competencia.mes:02d}-"
            f"{holerite.competencia.ano}{_sufixo(holerite.tipo)}-"
            f"{slug(holerite.nome)}.pdf")


def nome_da_folha(folha: FolhaDePagamento) -> str:
    """'holerites-11-2026.pdf' (e '-13-1' no 13º)."""

    return (f"holerites-{folha.competencia.mes:02d}-"
            f"{folha.competencia.ano}{_sufixo(folha.tipo)}.pdf")


def _sufixo(tipo: TipoFolha) -> str:
    """'' na folha mensal; '-13-1' ou '-13-2' nas parcelas do 13º."""

    if tipo is TipoFolha.DECIMO_TERCEIRO_1:
        return "-13-1"
    if tipo is TipoFolha.DECIMO_TERCEIRO_2:
        return "-13-2"
    return ""


def numero(valor) -> str:
    """'R$ 4.500,00' sem o 'R$': a tabela já avisa que é em reais."""

    return formatar_moeda(valor).removeprefix("R$ ")


def paragrafo(texto: str, estilo: str = "normal") -> Paragraph:
    """Um parágrafo; escape() protege os caracteres < > & do texto."""

    return Paragraph(escape(str(texto)), ESTILOS[estilo])


def campo(rotulo: str, valor: str) -> list:
    """O rótulo pequeno em cima e o valor embaixo, numa célula."""

    return [paragrafo(rotulo.upper(), "rotulo"), paragrafo(valor, "valor")]


def _cabecalho(holerite: Holerite) -> Table:
    """O título do recibo à esquerda e a competência em destaque."""

    tipo = ("Folha mensal" if holerite.tipo is TipoFolha.MENSAL
            else holerite.tipo.value)
    esquerda = [paragrafo("Recibo de pagamento de salário", "titulo"),
                paragrafo(tipo, "subtitulo")]
    direita = [paragrafo("COMPETÊNCIA", "rotulo_direita"),
               paragrafo(str(holerite.competencia), "destaque")]
    tabela = Table([[esquerda, direita]],
                   colWidths=[UTIL * 0.65, UTIL * 0.35])
    tabela.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return tabela


def _dados_da_pessoa(holerite: Holerite, empresa: Empresa | None) -> Table:
    """Nome, matrícula, cargo, setor e, se der, CPF e admissão."""

    pessoa = None
    if empresa is not None:
        pessoa = next((f for f in empresa.funcionarios()
                       if f.matricula == holerite.matricula), None)
    campos = [campo("Nome", holerite.nome),
              campo("Matrícula", str(holerite.matricula)),
              campo("Cargo", holerite.cargo),
              campo("Setor", holerite.setor),
              campo("Vínculo", holerite.vinculo)]
    if pessoa is not None:
        campos += [campo("CPF", formatar_cpf(pessoa.cpf)),
                   campo("Admissão", f"{pessoa.data_admissao:%d/%m/%Y}"),
                   campo("Salário atual", formatar_moeda(pessoa.salario))]
    # Quatro campos por linha; a última linha é completada com vazios.
    while len(campos) % 4:
        campos.append("")
    linhas = [campos[i:i + 4] for i in range(0, len(campos), 4)]
    larguras = [UTIL * 0.30, UTIL * 0.22, UTIL * 0.27, UTIL * 0.21]
    tabela = Table(linhas, colWidths=larguras)
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CINZA_CLARO),
        ("BOX", (0, 0), (-1, -1), 0.5, CINZA_BORDA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return tabela


def tabela_de_itens(itens, proventos, descontos,
                    compacta: bool = False) -> Table:
    """A tabela de proventos e descontos, com os totais no fim.

    Os encargos (o FGTS) ficam de fora: não entram no líquido. A
    rescisão usa a mesma tabela, compacta, porque tem mais linhas.
    """

    linhas = [["Descrição", "Proventos", "Descontos"]]
    for item in itens:
        if item.tipo is TipoItem.ENCARGO:
            continue
        valor = numero(item.valor)
        linhas.append([paragrafo(item.descricao),
                       valor if item.tipo is TipoItem.PROVENTO else "",
                       valor if item.tipo is TipoItem.DESCONTO else ""])
    linhas.append(["Totais", numero(proventos), numero(descontos)])
    tabela = Table(linhas, colWidths=[UTIL * 0.56, UTIL * 0.22,
                                      UTIL * 0.22], repeatRows=1)
    espaco = 2.5 if compacta else 5
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9 if compacta else 9.5),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), espaco),
        ("BOTTOMPADDING", (0, 0), (-1, -1), espaco),
        ("LINEBELOW", (0, 1), (-1, -2), 0.25, CINZA_BORDA),
        ("LINEABOVE", (0, -1), (-1, -1), 1, AZUL),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
    ]
    # Linhas zebradas entre o cabeçalho e os totais.
    for linha in range(2, len(linhas) - 1, 2):
        estilo.append(("BACKGROUND", (0, linha), (-1, linha), CINZA_CLARO))
    tabela.setStyle(TableStyle(estilo))
    return tabela


def faixa_do_liquido(valor) -> Table:
    """A faixa ciano com o líquido a receber, em destaque."""

    tabela = Table([["Líquido a receber", formatar_moeda(valor)]],
                   colWidths=[UTIL * 0.56, UTIL * 0.44])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CIANO),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (0, 0), 11),
        ("FONTSIZE", (1, 0), (1, 0), 15),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
    ]))
    return tabela


def assinaturas(esquerda: str = "Data",
                direita: str = "Assinatura do funcionário") -> Table:
    """Duas linhas para preencher, com o rótulo embaixo de cada uma."""

    # A coluna do meio, vazia, separa as duas linhas de preencher.
    linhas = [["", "", ""],
              [paragrafo(esquerda, "centro"), "",
               paragrafo(direita, "centro")]]
    tabela = Table(linhas, colWidths=[UTIL * 0.28, UTIL * 0.1,
                                      UTIL * 0.62],
                   rowHeights=[16 * mm, None])
    tabela.setStyle(TableStyle([
        ("LINEABOVE", (0, 1), (0, 1), 0.6, colors.black),
        ("LINEABOVE", (2, 1), (2, 1), 0.6, colors.black),
    ]))
    return tabela


def conteudo_do_holerite(holerite: Holerite,
                         empresa: Empresa | None = None) -> list:
    """Os blocos de um holerite, na ordem em que aparecem na página."""

    conteudo = [_cabecalho(holerite), Spacer(1, 6 * mm),
                _dados_da_pessoa(holerite, empresa), Spacer(1, 6 * mm),
                paragrafo("Valores em reais (R$).", "nota"),
                Spacer(1, 1.5 * mm),
                tabela_de_itens(holerite.itens(), holerite.total_proventos(),
                                holerite.total_descontos()),
                Spacer(1, 4 * mm), faixa_do_liquido(holerite.liquido())]
    fgts = holerite.total_encargos()
    if fgts:
        conteudo += [Spacer(1, 3 * mm),
                     paragrafo(f"FGTS do mês: {formatar_moeda(fgts)}, "
                               f"depositado pela empresa na conta vinculada "
                               f"do funcionário. Não entra no líquido.",
                               "nota")]
    conteudo += [Spacer(1, 14 * mm),
                 paragrafo("Declaro ter recebido a importância líquida "
                           "discriminada neste recibo."),
                 Spacer(1, 2 * mm), assinaturas()]
    return conteudo


def gerar_holerites(holerites: list[Holerite], empresa: Empresa,
                    caminho: Path, agora: datetime | None = None) -> Path:
    """Um PDF com os holerites, um por página."""

    conteudo = []
    for numero, holerite in enumerate(holerites):
        if numero:
            conteudo.append(PageBreak())
        conteudo += conteudo_do_holerite(holerite, empresa)
    return montar_pdf(caminho, empresa.nome, TITULO, conteudo, agora)


def salvar_holerite(holerite: Holerite, empresa: Empresa, pasta: Path,
                    agora: datetime | None = None) -> Path:
    """Grava o PDF de um holerite na pasta e devolve o caminho."""

    caminho = preparar(pasta, nome_do_holerite(holerite))
    return gerar_holerites([holerite], empresa, caminho, agora)


def salvar_folha(folha: FolhaDePagamento, empresa: Empresa, pasta: Path,
                 agora: datetime | None = None) -> Path:
    """Grava num PDF só todos os holerites da folha."""

    caminho = preparar(pasta, nome_da_folha(folha))
    return gerar_holerites(folha.holerites(), empresa, caminho, agora)
