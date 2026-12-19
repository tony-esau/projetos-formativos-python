"""A declaração de vínculo em PDF, que bancos, escolas e órgãos
públicos costumam pedir.

O texto muda com a situação da pessoa: quem é CLT ou estagiário
"trabalha" na empresa, e quem é PJ "presta serviços". Quem já saiu
aparece no passado, com a data de saída.
"""

from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from rh.exportacao.arquivos import com_data, preparar
from rh.exportacao.pdf_comum import ESTILOS, UTIL, montar_pdf
from rh.formatacao import MESES, formatar_cpf, formatar_moeda
from rh.organizacao.empresa import Empresa
from rh.pessoas.funcionario import Funcionario

TITULO = "Declaração"

# Para cada vínculo: o verbo no presente, no passado e o tipo de
# contrato, como aparecem no texto.
TEXTOS_DO_VINCULO = {
    "CLT": ("trabalha nesta empresa", "trabalhou nesta empresa",
            "com vínculo empregatício regido pela Consolidação das Leis "
            "do Trabalho (CLT)"),
    "Estágio": ("realiza estágio nesta empresa",
                "realizou estágio nesta empresa",
                "com termo de compromisso de estágio, nos termos da "
                "Lei 11.788/2008"),
    "PJ": ("presta serviços a esta empresa",
           "prestou serviços a esta empresa",
           "por meio de contrato de prestação de serviços como pessoa "
           "jurídica"),
}


def nome_de_arquivo(funcionario: Funcionario, hoje: date) -> str:
    """'declaracao-de-vinculo-ana-souza-17-12-2026.pdf'."""

    return com_data(f"Declaração de vínculo {funcionario.nome}", hoje,
                    "pdf")


def data_por_extenso(dia: date) -> str:
    """'17 de dezembro de 2026'."""

    return f"{dia.day} de {MESES[dia.month - 1]} de {dia.year}"


def texto_da_declaracao(funcionario: Funcionario,
                        incluir_salario: bool) -> str:
    """O parágrafo principal, já com os dados da pessoa."""

    presente, passado, contrato = TEXTOS_DO_VINCULO.get(
        funcionario.vinculo.tipo(), TEXTOS_DO_VINCULO["CLT"])
    admissao = f"{funcionario.data_admissao:%d/%m/%Y}"
    if funcionario.ativo:
        periodo = f"{presente} desde {admissao}"
        cargo = "ocupando o cargo de"
    else:
        saida = f"{funcionario.data_desligamento:%d/%m/%Y}"
        periodo = f"{passado} de {admissao} a {saida}"
        cargo = "no cargo de"
    texto = (f"Declaramos, para os devidos fins, que <b>"
             f"{escape(funcionario.nome)}</b>, inscrito(a) no CPF sob o "
             f"nº {formatar_cpf(funcionario.cpf)}, matrícula "
             f"{funcionario.matricula}, {periodo}, {cargo} "
             f"{escape(funcionario.cargo.nome)} no setor "
             f"{escape(funcionario.setor.nome)}, {contrato}.")
    if incluir_salario and funcionario.ativo:
        texto += (f" Sua remuneração mensal atual é de "
                  f"<b>{formatar_moeda(funcionario.salario)}</b>.")
    return texto


def _assinatura(emitida_por: Funcionario | None, empresa: Empresa) -> Table:
    """A linha de assinatura, com quem emitiu (ou só o RH)."""

    if emitida_por is not None:
        textos = [f"<b>{escape(emitida_por.nome)}</b>",
                  escape(emitida_por.cargo.nome)]
    else:
        textos = ["<b>Departamento de Recursos Humanos</b>"]
    textos.append(escape(empresa.nome))
    linhas = [[""]] + [[Paragraph(t, ESTILOS["centro"])] for t in textos]
    tabela = Table(linhas, colWidths=[UTIL * 0.6],
                   rowHeights=[18 * mm] + [None] * len(textos))
    tabela.setStyle(TableStyle([
        ("LINEABOVE", (0, 1), (0, 1), 0.6, ESTILOS["normal"].textColor),
        ("TOPPADDING", (0, 1), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 1),
    ]))
    return tabela


def gerar_declaracao(funcionario: Funcionario, empresa: Empresa,
                     caminho: Path, incluir_salario: bool = False,
                     emitida_por: Funcionario | None = None,
                     agora: datetime | None = None) -> Path:
    """Gera a declaração de vínculo no caminho dado."""

    agora = agora or datetime.now()
    titulo = Paragraph("DECLARAÇÃO DE VÍNCULO",
                       ESTILOS["titulo"].clone("titulo_centro",
                                               alignment=1, fontSize=18))
    conteudo = [Spacer(1, 18 * mm), titulo, Spacer(1, 22 * mm),
                Paragraph(texto_da_declaracao(funcionario, incluir_salario),
                          ESTILOS["corpo"]),
                Spacer(1, 6 * mm),
                Paragraph("Por ser verdade, firmamos a presente "
                          "declaração.", ESTILOS["corpo"]),
                Spacer(1, 16 * mm),
                Paragraph(f"{data_por_extenso(agora.date())}.",
                          ESTILOS["direita"].clone("data", fontSize=12)),
                Spacer(1, 24 * mm), _assinatura(emitida_por, empresa)]
    return montar_pdf(caminho, empresa.nome, TITULO, conteudo, agora)


def salvar_declaracao(funcionario: Funcionario, empresa: Empresa,
                      pasta: Path, incluir_salario: bool = False,
                      emitida_por: Funcionario | None = None,
                      agora: datetime | None = None) -> Path:
    """Grava a declaração na pasta e devolve o caminho."""

    agora = agora or datetime.now()
    caminho = preparar(pasta, nome_de_arquivo(funcionario, agora.date()))
    return gerar_declaracao(funcionario, empresa, caminho, incluir_salario,
                            emitida_por, agora)
