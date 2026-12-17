import csv
from datetime import date
from decimal import Decimal

import pytest

from rh.armazenamento.csv_relatorio import (nome_de_arquivo, salvar_csv,
                                            valor_para_csv)
from rh.relatorios.relatorio import Coluna, Relatorio, TipoColuna as T

HOJE = date(2026, 12, 17)


@pytest.fixture
def relatorio():
    return Relatorio("Férias a vencer: TI & RH",
                     (Coluna("Nome"), Coluna("Valor", T.DINHEIRO),
                      Coluna("Limite", T.DATA)),
                     [("José Ávila", Decimal("1234.5"), date(2027, 1, 8)),
                      ("Ana; Souza", None, None)])


@pytest.mark.parametrize("valor, tipo, esperado", [
    (Decimal("1234.5"), T.DINHEIRO, "1234,50"),
    (Decimal("12.345"), T.PERCENTUAL, "12,35"),
    (Decimal("0.5"), T.DECIMAL, "0,50"),
    (date(2027, 1, 8), T.DATA, "08/01/2027"),
    (3, T.INTEIRO, "3"),
    ("Ana", T.TEXTO, "Ana"),
    (None, T.DINHEIRO, ""),
])
def test_valor_para_csv(valor, tipo, esperado):
    assert valor_para_csv(valor, tipo) == esperado


def test_nome_de_arquivo_sem_acentos(relatorio):
    assert nome_de_arquivo(relatorio, HOJE) == \
        "ferias-a-vencer-ti-rh-2026-12-17.csv"


def test_salvar_csv(relatorio, tmp_path):
    caminho = salvar_csv(relatorio, tmp_path / "relatorios", HOJE)
    assert caminho.parent == tmp_path / "relatorios"
    # A marca do UTF-8 que o Excel procura vem no começo do arquivo.
    assert caminho.read_bytes().startswith(b"\xef\xbb\xbf")
    with open(caminho, newline="", encoding="utf-8-sig") as arquivo:
        linhas = list(csv.reader(arquivo, delimiter=";"))
    assert linhas == [["Nome", "Valor", "Limite"],
                      ["José Ávila", "1234,50", "08/01/2027"],
                      # O ; dentro do texto vem entre aspas no arquivo,
                      # e o leitor devolve o texto inteiro.
                      ["Ana; Souza", "", ""]]
