"""As telas que geram arquivos: holerite e declaração em PDF,
relatórios em Excel ou CSV e o painel completo no Excel.

As bibliotecas de PDF e de Excel são importadas só na hora de gerar o
arquivo. Assim, o sistema abre mesmo sem elas instaladas, e só essas
opções avisam o que falta.
"""

import os
import subprocess
import sys
from pathlib import Path

from interface import entrada, tela
from rh.armazenamento.csv_relatorio import salvar_csv
from rh.folha.folha_pagamento import FolhaDePagamento
from rh.folha.holerite import Holerite
from rh.organizacao.empresa import Empresa
from rh.pessoas.funcionario import Funcionario
from rh.relatorios.relatorio import Relatorio

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"
PASTA_DOCUMENTOS = PASTA_DADOS / "documentos"
PASTA_RELATORIOS = PASTA_DADOS / "relatorios"

FORMATOS = ("Planilha do Excel (.xlsx), com gráfico",
            "CSV, texto que qualquer planilha abre")


def avisar_biblioteca(erro: ModuleNotFoundError):
    """Explica como instalar a biblioteca que faltou."""

    # erro.name pode vir como 'reportlab.lib'; o pacote é a 1ª parte.
    pacote = (erro.name or "").split(".")[0]
    tela.erro(f"Para gerar este arquivo, falta a biblioteca {pacote}.")
    tela.info("Na pasta do projeto, rode: pip install -r requirements.txt")


def abrir_pasta(pasta: Path) -> bool:
    """Abre a pasta no gerenciador de arquivos. False se não deu.

    Cada sistema tem o seu jeito: o Windows usa os.startfile, o macOS
    o comando 'open' e o Linux o 'xdg-open'. Popen dispara o programa
    sem esperar ele fechar.
    """

    try:
        if sys.platform.startswith("win"):
            os.startfile(pasta)
        else:
            comando = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([comando, str(pasta)],
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


def arquivo_pronto(caminho: Path, mensagem: str):
    """Mostra onde o arquivo ficou e oferece abrir a pasta.

    Abrir a pasta ajuda a levar o arquivo para outro lugar (o Google
    Planilhas, um e-mail): é só arrastar de lá.
    """

    tela.sucesso(f"{mensagem}: {caminho.name}")
    tela.info("Pasta:")
    tela.caminho(str(caminho.parent))
    if entrada.confirmar("Abrir a pasta do arquivo?") and \
            not abrir_pasta(caminho.parent):
        tela.aviso("Não deu para abrir a pasta daqui. Ela está no caminho "
                   "acima.")


def oferecer_pdf_do_holerite(holerite: Holerite, empresa: Empresa,
                             pasta: Path = PASTA_DOCUMENTOS):
    """Pergunta se quer o holerite em PDF e, se sim, gera."""

    if not entrada.confirmar("\nSalvar este holerite em PDF?"):
        return
    try:
        from rh.exportacao.holerite_pdf import salvar_holerite
    except ModuleNotFoundError as erro:
        avisar_biblioteca(erro)
        return
    arquivo_pronto(salvar_holerite(holerite, empresa, pasta), "PDF salvo")


def folha_em_pdf(folha: FolhaDePagamento, empresa: Empresa,
                 pasta: Path = PASTA_DOCUMENTOS):
    """Gera um PDF com todos os holerites da folha, um por página."""

    try:
        from rh.exportacao.holerite_pdf import salvar_folha
    except ModuleNotFoundError as erro:
        avisar_biblioteca(erro)
        return
    arquivo_pronto(salvar_folha(folha, empresa, pasta),
                   f"{len(folha.holerites())} holerite(s) salvos")


def termo_de_rescisao(funcionario: Funcionario, empresa: Empresa,
                      pasta: Path = PASTA_DOCUMENTOS):
    """Gera o termo de rescisão de quem saiu com o cálculo."""

    try:
        from rh.exportacao.rescisao_pdf import salvar_termo
    except ModuleNotFoundError as erro:
        avisar_biblioteca(erro)
        return
    arquivo_pronto(salvar_termo(funcionario, funcionario.rescisao, empresa,
                                pasta), "Termo salvo")


def declaracao_de_vinculo(funcionario: Funcionario, empresa: Empresa,
                          emitida_por: Funcionario | None = None,
                          pasta: Path = PASTA_DOCUMENTOS):
    """Gera a declaração de vínculo, com ou sem o salário."""

    incluir_salario = funcionario.ativo and entrada.confirmar(
        "Incluir o salário atual na declaração?")
    try:
        from rh.exportacao.declaracao_pdf import salvar_declaracao
    except ModuleNotFoundError as erro:
        avisar_biblioteca(erro)
        return
    arquivo_pronto(salvar_declaracao(funcionario, empresa, pasta,
                                     incluir_salario, emitida_por),
                   "Declaração salva")


def exportar_relatorio(relatorio: Relatorio,
                       pasta: Path = PASTA_RELATORIOS):
    """Oferece gravar o relatório no Excel ou em CSV (0 não grava)."""

    formato = entrada.escolher_item("Exportar este relatório", FORMATOS,
                                    cancelar="Não exportar")
    if formato is None:
        return
    if formato == FORMATOS[1]:
        caminho = salvar_csv(relatorio, pasta, entrada.hoje())
    else:
        try:
            from rh.exportacao.excel import salvar_xlsx
        except ModuleNotFoundError as erro:
            avisar_biblioteca(erro)
            return
        caminho = salvar_xlsx(relatorio, pasta, entrada.hoje())
    arquivo_pronto(caminho, "Arquivo salvo")


def painel_no_excel(empresa: Empresa, pasta: Path = PASTA_RELATORIOS):
    """Gera a planilha com o resumo, os gráficos e todos os dados."""

    try:
        from rh.exportacao.painel_excel import gerar_painel
    except ModuleNotFoundError as erro:
        avisar_biblioteca(erro)
        return
    tela.info("A primeira aba tem os indicadores e os gráficos; as outras "
              "trazem o cadastro, os holerites e cada relatório.")
    arquivo_pronto(gerar_painel(empresa, pasta), "Painel salvo")
