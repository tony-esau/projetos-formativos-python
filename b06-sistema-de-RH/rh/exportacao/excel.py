"""Exporta relatórios para Excel (.xlsx), com formatação e gráfico.

Diferente do CSV, a planilha guarda o tipo de cada valor: dinheiro
aparece como R$, porcentagem como %, data como data. O Excel e o
LibreOffice mostram tudo no formato da língua do computador, então os
números saem com vírgula nos centavos num computador em português.
"""

from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import DataPoint
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from rh.exportacao.arquivos import com_data, preparar, slug
from rh.relatorios.relatorio import Relatorio, TipoColuna
from rh.relatorios.relatorios_rh import ABREVIACOES

# As mesmas cores dos PDFs e dos diagramas do projeto.
AZUL = "2F4A6D"
CIANO = "3FA7B5"
CINZA_CLARO = "F2F4F7"
CINZA = "6B7785"
PALETA = (AZUL, CIANO, "E0A458", "8E6C8A", "5B8C5A", "C8553D")

# O formato de número de cada tipo de coluna. O Excel troca o ponto e
# a vírgula conforme a língua do computador.
FORMATOS = {
    TipoColuna.TEXTO: "@",
    TipoColuna.INTEIRO: "0",
    TipoColuna.DECIMAL: "#,##0.00",
    TipoColuna.DINHEIRO: '"R$" #,##0.00',
    TipoColuna.PERCENTUAL: "0.0%",
    TipoColuna.DATA: "dd/mm/yyyy",
}

# Gráfico de cada relatório: o começo do título (sem acentos), o tipo
# de gráfico, a coluna das categorias e as colunas dos valores.
GRAFICOS = {
    "quadro de pessoal": ("barra", "Setor", ("CLT", "Estágio", "PJ")),
    "salarios por cargo": ("barra", "Cargo", ("Média",)),
    "faltas de": ("barra", "Setor", ("Faltas",)),
    "folha de": ("pizza", "Setor", ("Custo",)),
    "evolucao da folha": ("linha", "Mês", ("Proventos", "Líquido")),
    "custo mensal dos beneficios": ("barra", "Benefício",
                                    ("Empresa paga",
                                     "Funcionários pagam")),
    "desempenho de": ("barra", "Setor", ("Nota média",)),
    "distribuicao das notas": ("barra", "Descrição", ("Pessoas",)),
    "funil de recrutamento": ("barra", "Vaga",
                              ABREVIACOES),
}

FINA = Side(style="thin", color="C9CED6")
LARGURA_MAXIMA_DA_COLUNA = 45


def nome_de_arquivo(relatorio: Relatorio, hoje: date) -> str:
    """'Férias a vencer' vira 'ferias-a-vencer-17-12-2026.xlsx'."""

    return com_data(relatorio.titulo, hoje, "xlsx")


def nome_da_aba(titulo: str) -> str:
    """Um nome que o Excel aceita: até 31 letras e sem []:*?/\\."""

    for proibido in "[]:*?/\\":
        titulo = titulo.replace(proibido, "-")
    return titulo[:31]


def valor_para_excel(valor, tipo: TipoColuna):
    """O valor do jeito que a célula guarda.

    Decimal vira float (a planilha não tem Decimal), e a porcentagem é
    dividida por 100: na planilha, 15,4% é o número 0,154.
    """

    if isinstance(valor, Decimal):
        valor = float(valor)
    if tipo is TipoColuna.PERCENTUAL and valor is not None:
        valor = valor / 100
    return valor


def e_total(linha: tuple) -> bool:
    """True para a linha de totais, que fica fora do filtro e do gráfico.
    """

    return bool(linha) and str(linha[0]) in ("Total", "Totais")


def escrever_relatorio(aba: Worksheet, relatorio: Relatorio,
                       linha: int = 1) -> tuple[int, int, int]:
    """Escreve o título, a tabela e a observação a partir da linha.

    Devolve (linha do cabeçalho, última linha de dados sem o total,
    próxima linha livre), para o gráfico saber onde estão os dados.
    """

    colunas = relatorio.colunas
    aba.cell(linha, 1, relatorio.titulo).font = Font(size=14, bold=True,
                                                     color=AZUL)
    cabecalho = linha + 2
    for numero, coluna in enumerate(colunas, start=1):
        celula = aba.cell(cabecalho, numero, coluna.titulo)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor=AZUL)
        celula.alignment = Alignment(
            horizontal="left" if coluna.tipo is TipoColuna.TEXTO
            else "right", vertical="center")
    atual = cabecalho
    for indice, valores in enumerate(relatorio.linhas):
        atual += 1
        total = e_total(valores)
        for numero, (coluna, valor) in enumerate(zip(colunas, valores),
                                                 start=1):
            celula = aba.cell(atual, numero,
                              valor_para_excel(valor, coluna.tipo))
            celula.number_format = FORMATOS[coluna.tipo]
            if total:
                celula.font = Font(bold=True)
                celula.border = Border(top=Side(style="medium",
                                                color=AZUL))
            elif indice % 2:
                # Linhas zebradas, para o olho não se perder.
                celula.fill = PatternFill("solid", fgColor=CINZA_CLARO)
            if valor is None:
                celula.value = "-"
                celula.alignment = Alignment(horizontal="right")
    ultima = atual - 1 if relatorio.linhas and \
        e_total(relatorio.linhas[-1]) else atual
    if relatorio.linhas:
        # O filtro vai do cabeçalho até a última linha sem o total.
        aba.auto_filter.ref = (f"A{cabecalho}:"
                               f"{get_column_letter(len(colunas))}{ultima}")
    proxima = atual + 2
    if relatorio.observacao:
        aba.cell(proxima, 1, relatorio.observacao).font = Font(
            italic=True, color=CINZA)
        proxima += 2
    ajustar_larguras(aba, relatorio, cabecalho)
    return cabecalho, ultima, proxima


def ajustar_larguras(aba: Worksheet, relatorio: Relatorio, cabecalho: int):
    """Cada coluna fica da largura do maior texto dela, com folga.

    O título do relatório, na primeira coluna, não conta: ele pode
    passar por cima das colunas vizinhas.
    """

    textos = relatorio.textos()
    for numero, titulo in enumerate(relatorio.titulos()):
        maior = max([len(titulo), *(len(t[numero]) for t in textos)])
        letra = get_column_letter(numero + 1)
        atual = aba.column_dimensions[letra].width or 0
        aba.column_dimensions[letra].width = max(
            atual, min(maior + 3, LARGURA_MAXIMA_DA_COLUNA))
    aba.freeze_panes = aba.cell(cabecalho + 1, 1)


def grafico_do_relatorio(relatorio: Relatorio):
    """O gráfico que combina com o relatório, ou None."""

    titulo = slug(relatorio.titulo).replace("-", " ")
    for comeco, grafico in GRAFICOS.items():
        if titulo.startswith(comeco):
            return grafico
    return None


def criar_grafico(aba: Worksheet, relatorio: Relatorio, cabecalho: int,
                  ultima: int):
    """Monta o gráfico com os dados que já estão na aba, ou None.

    Os gráficos apontam para as células: se a pessoa mudar um número
    na planilha, o gráfico muda junto.
    """

    escolhido = grafico_do_relatorio(relatorio)
    if escolhido is None or ultima <= cabecalho:
        return None
    tipo, categoria, valores = escolhido
    titulos = relatorio.titulos()
    if categoria not in titulos or \
            not all(v in titulos for v in valores):
        return None
    classe = {"barra": BarChart, "linha": LineChart,
              "pizza": PieChart}[tipo]
    grafico = classe()
    grafico.title = relatorio.titulo
    grafico.height, grafico.width = 9, 18
    for valor in valores:
        coluna = titulos.index(valor) + 1
        dados = Reference(aba, min_col=coluna, min_row=cabecalho,
                          max_row=ultima)
        grafico.add_data(dados, titles_from_data=True)
    coluna = titulos.index(categoria) + 1
    grafico.set_categories(Reference(aba, min_col=coluna,
                                     min_row=cabecalho + 1, max_row=ultima))
    _pintar(grafico, tipo)
    return grafico


def _pintar(grafico, tipo: str):
    """As cores do projeto e os detalhes de cada tipo de gráfico."""

    if tipo == "pizza":
        # Na pizza, cada fatia (cada ponto da série) ganha uma cor, e o
        # rótulo mostra só a porcentagem; o nome fica na legenda.
        serie = grafico.series[0]
        for indice, cor in enumerate(PALETA):
            fatia = DataPoint(idx=indice)
            fatia.graphicalProperties.solidFill = cor
            fatia.graphicalProperties.line.solidFill = "FFFFFF"
            serie.dPt.append(fatia)
        serie.dLbls = DataLabelList()
        serie.dLbls.showPercent = True
        for campo in ("showVal", "showSerName", "showCatName",
                      "showLegendKey"):
            setattr(serie.dLbls, campo, False)
        grafico.legend.position = "r"
        return
    for cor, serie in zip(PALETA, grafico.series):
        serie.graphicalProperties.line.solidFill = cor
        if tipo == "barra":
            serie.graphicalProperties.solidFill = cor
        else:
            serie.graphicalProperties.line.width = 28000
            serie.smooth = False
    if tipo == "barra":
        grafico.type = "col"
        grafico.gapWidth = 60
    grafico.legend.position = "b"
    grafico.y_axis.majorGridlines = None
    # Sem isso, as versões novas do Excel escondem os eixos.
    grafico.x_axis.delete = False
    grafico.y_axis.delete = False


def colocar_relatorio(aba: Worksheet, relatorio: Relatorio,
                      linha: int = 1) -> int:
    """Escreve o relatório e, se houver, o gráfico ao lado da tabela.

    Devolve a próxima linha livre.
    """

    cabecalho, ultima, proxima = escrever_relatorio(aba, relatorio, linha)
    grafico = criar_grafico(aba, relatorio, cabecalho, ultima)
    if grafico is not None:
        coluna = get_column_letter(len(relatorio.colunas) + 2)
        aba.add_chart(grafico, f"{coluna}{cabecalho}")
        # O gráfico ocupa umas 18 linhas; a próxima tabela vem depois.
        proxima = max(proxima, cabecalho + 20)
    return proxima


def salvar_xlsx(relatorio: Relatorio, pasta: Path,
                hoje: date | None = None) -> Path:
    """Grava o relatório numa planilha e devolve o caminho."""

    caminho = preparar(pasta, nome_de_arquivo(relatorio,
                                              hoje or date.today()))
    planilha = Workbook()
    aba = planilha.active
    aba.title = nome_da_aba(relatorio.titulo)
    colocar_relatorio(aba, relatorio)
    planilha.save(caminho)
    return caminho
