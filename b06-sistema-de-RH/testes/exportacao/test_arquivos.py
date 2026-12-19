from datetime import date

from rh.exportacao.arquivos import com_data, preparar, slug


def test_slug_tira_acentos_e_simbolos():
    assert slug("  Férias a vencer: TI & RH ") == "ferias-a-vencer-ti-rh"


def test_nome_com_data_brasileira():
    assert com_data("Painel de RH", date(2026, 12, 17), "xlsx") == \
        "painel-de-rh-17-12-2026.xlsx"


def test_preparar_cria_a_pasta(tmp_path):
    caminho = preparar(tmp_path / "a" / "b", "x.pdf")
    assert caminho.parent.is_dir() and caminho.name == "x.pdf"
