"""O termo de rescisão em PDF: o acerto de quem saiu, para assinar.

Usa os mesmos blocos do holerite (a tabela de itens, a faixa do
líquido e as assinaturas), com os dados da saída no lugar do mês.
"""

from datetime import datetime
from pathlib import Path

from reportlab.lib.units import mm
from reportlab.platypus import Spacer, Table, TableStyle

from rh.exportacao.arquivos import com_data, preparar
from rh.exportacao.holerite_pdf import (campo, faixa_do_liquido,
                                        paragrafo, tabela_de_itens)
from rh.exportacao.pdf_comum import (CINZA_BORDA, CINZA_CLARO, TEXTO, UTIL,
                                     montar_pdf)
from rh.folha.item_holerite import TipoItem
from rh.folha.rescisao import Rescisao
from rh.formatacao import formatar_cpf, formatar_moeda
from rh.organizacao.empresa import Empresa
from rh.pessoas.funcionario import Funcionario

TITULO = "Termo de rescisão"


def nome_de_arquivo(funcionario: Funcionario, rescisao: Rescisao) -> str:
    """'rescisao-bruno-reis-17-12-2026.pdf'."""

    return com_data(f"Rescisão {funcionario.nome}", rescisao.data, "pdf")


def _cabecalho(rescisao: Rescisao) -> Table:
    """O título, o motivo e a data de saída em destaque."""

    tabela = Table([[[paragrafo("Termo de rescisão do contrato", "titulo"),
                      paragrafo(rescisao.motivo.value, "subtitulo")],
                     [paragrafo("SAÍDA", "rotulo_direita"),
                      paragrafo(f"{rescisao.data:%d/%m/%Y}", "destaque")]]],
                   colWidths=[UTIL * 0.62, UTIL * 0.38])
    tabela.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return tabela


def texto_do_aviso(rescisao: Rescisao) -> str:
    """'42 dias, indenizado' ou 'Não indenizado'."""

    if rescisao.aviso_indenizado:
        return f"{rescisao.dias_de_aviso} dias, indenizado"
    return "Não indenizado"


def _dados(funcionario: Funcionario, rescisao: Rescisao) -> Table:
    """Os dados da pessoa e do contrato, em cinco colunas."""

    linhas = [[campo("Nome", funcionario.nome),
               campo("Matrícula", str(funcionario.matricula)),
               campo("CPF", formatar_cpf(funcionario.cpf)),
               campo("Vínculo", funcionario.vinculo.tipo()),
               campo("Admissão", f"{funcionario.data_admissao:%d/%m/%Y}")],
              [campo("Cargo", funcionario.cargo.nome),
               campo("Setor", funcionario.setor.nome),
               campo("Salário", formatar_moeda(funcionario.salario)),
               campo("Aviso prévio", texto_do_aviso(rescisao)),
               campo("Fim com o aviso",
                     f"{rescisao.data_projetada:%d/%m/%Y}")]]
    tabela = Table(linhas, colWidths=[UTIL * 0.27, UTIL * 0.15,
                                      UTIL * 0.21, UTIL * 0.19,
                                      UTIL * 0.18])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CINZA_CLARO),
        ("BOX", (0, 0), (-1, -1), 0.5, CINZA_BORDA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return tabela


def _notas(rescisao: Rescisao) -> list:
    """O FGTS e a multa (fora do líquido) e os avisos do cálculo."""

    notas = [f"{item.descricao}: {formatar_moeda(item.valor)}"
             for item in rescisao.itens if item.tipo is TipoItem.ENCARGO]
    texto = []
    if notas:
        texto.append("Depositados pela empresa na conta do FGTS, fora do "
                     "líquido: " + "; ".join(notas) + ".")
    if any(i.descricao.startswith("Multa") for i in rescisao.itens):
        texto.append("A multa considera os depósitos registrados no "
                     "sistema; o valor final sai do extrato do FGTS.")
    if not rescisao.saldo_na_rescisao:
        texto.append(f"O saldo de salário de {rescisao.data:%m/%Y} já foi "
                     f"pago na folha do mês.")
    if rescisao.tabela_ano != rescisao.data.year:
        texto.append(f"INSS e IRRF calculados com as tabelas de "
                     f"{rescisao.tabela_ano}.")
    return [paragrafo(t, "nota") for t in texto]


def _assinaturas(empresa: Empresa) -> Table:
    """A data e as duas assinaturas, lado a lado, para caber numa
    página só."""

    linhas = [["", "", ""],
              [paragrafo("Assinatura do empregado", "centro"), "",
               paragrafo(f"{empresa.nome}, Recursos Humanos", "centro")]]
    tabela = Table(linhas, colWidths=[UTIL * 0.46, UTIL * 0.08,
                                      UTIL * 0.46],
                   rowHeights=[13 * mm, None])
    tabela.setStyle(TableStyle([
        ("LINEABOVE", (0, 1), (0, 1), 0.6, TEXTO),
        ("LINEABOVE", (2, 1), (2, 1), 0.6, TEXTO),
    ]))
    return tabela


def gerar_termo(funcionario: Funcionario, rescisao: Rescisao,
                empresa: Empresa, caminho: Path,
                agora: datetime | None = None) -> Path:
    """Gera o termo de rescisão no caminho dado."""

    conteudo = [_cabecalho(rescisao), Spacer(1, 4 * mm),
                _dados(funcionario, rescisao), Spacer(1, 4 * mm),
                paragrafo("Valores em reais (R$).", "nota"),
                Spacer(1, 1.5 * mm),
                tabela_de_itens(rescisao.itens, rescisao.total_proventos(),
                                rescisao.total_descontos(), compacta=True),
                Spacer(1, 4 * mm), faixa_do_liquido(rescisao.liquido()),
                Spacer(1, 2 * mm), *_notas(rescisao),
                Spacer(1, 5 * mm),
                paragrafo("Declaro ter recebido as verbas rescisórias "
                          "discriminadas neste termo. Data: "
                          "____/____/________"),
                Spacer(1, 2 * mm), _assinaturas(empresa)]
    return montar_pdf(caminho, empresa.nome, TITULO, conteudo, agora)


def salvar_termo(funcionario: Funcionario, rescisao: Rescisao,
                 empresa: Empresa, pasta: Path,
                 agora: datetime | None = None) -> Path:
    """Grava o termo na pasta e devolve o caminho."""

    caminho = preparar(pasta, nome_de_arquivo(funcionario, rescisao))
    return gerar_termo(funcionario, rescisao, empresa, caminho, agora)
