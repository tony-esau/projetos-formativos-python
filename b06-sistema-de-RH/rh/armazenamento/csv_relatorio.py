"""Exporta um relatório para CSV, que abre em qualquer planilha.

O CSV sai no jeito que o Excel em português espera: ponto e vírgula
separando as colunas (porque a vírgula é a dos centavos) e números
sem 'R$' nem separador de milhar, para a planilha poder somar.
"""

import csv
import re
import unicodedata
from datetime import date
from pathlib import Path

from rh.formatacao import formatar_decimal
from rh.relatorios.relatorio import Relatorio, TipoColuna


def valor_para_csv(valor, tipo: TipoColuna) -> str:
    """O valor como a planilha entende: 1234.5 vira '1234,50'."""

    if valor is None:
        return ""
    if tipo is TipoColuna.DATA:
        return valor.strftime("%d/%m/%Y")
    if tipo in (TipoColuna.DINHEIRO, TipoColuna.PERCENTUAL,
                TipoColuna.DECIMAL):
        return formatar_decimal(valor, 2)
    return str(valor)


def nome_de_arquivo(relatorio: Relatorio, hoje: date) -> str:
    """'Férias a vencer' vira 'ferias-a-vencer-2026-12-17.csv'.

    unicodedata.normalize("NFKD") separa a letra do acento ('é' vira
    'e' + acento), e o encode para ASCII com 'ignore' joga fora o que
    sobrou de acento. Depois, tudo que não é letra nem número vira '-'.
    """

    texto = unicodedata.normalize("NFKD", relatorio.titulo)
    texto = texto.encode("ascii", "ignore").decode().lower()
    texto = re.sub(r"[^a-z0-9]+", "-", texto).strip("-")
    return f"{texto}-{hoje.isoformat()}.csv"


def salvar_csv(relatorio: Relatorio, pasta: Path,
               hoje: date | None = None) -> Path:
    """Grava o relatório na pasta e devolve o caminho do arquivo.

    newline="" deixa o módulo csv cuidar das quebras de linha (sem
    isso, o Windows ganharia uma linha em branco entre as linhas).
    'utf-8-sig' põe uma marca no começo do arquivo que avisa ao Excel
    que o texto é UTF-8, e assim os acentos aparecem certos.
    """

    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / nome_de_arquivo(relatorio, hoje or date.today())
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(relatorio.titulos())
        for linha in relatorio.linhas:
            escritor.writerow(
                valor_para_csv(valor, coluna.tipo)
                for valor, coluna in zip(linha, relatorio.colunas))
    return caminho
