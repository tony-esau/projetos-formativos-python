from datetime import datetime

import pytest

from rh.armazenamento import backup
from rh.armazenamento.json_empresa import carregar, salvar
from rh.excecoes import ArquivoInvalido
from rh.organizacao.empresa import Empresa

MANHA = datetime(2026, 12, 17, 9, 30, 5)
TARDE = datetime(2026, 12, 17, 15, 40, 12)
AMANHA = datetime(2026, 12, 18, 8, 0, 0)


@pytest.fixture
def arquivo(tmp_path):
    caminho = tmp_path / "empresa.json"
    salvar(Empresa("Antiga Ltda"), caminho)
    return caminho


def test_nome_com_data_e_hora():
    assert backup.nome_do_backup(TARDE) == \
        "empresa-17-12-2026-15h40m12s.json"


def test_fazer_e_listar(arquivo):
    backup.fazer_backup(arquivo, MANHA)
    feito = backup.fazer_backup(arquivo, TARDE)
    assert feito.caminho.parent == arquivo.parent / "backups"
    # Um arquivo de outro nome na pasta é ignorado.
    (arquivo.parent / "backups" / "anotacoes.txt").write_text("x")
    lista = backup.listar(arquivo)
    assert [b.momento for b in lista] == [TARDE, MANHA]
    assert str(lista[0]).startswith("17/12/2026 às 15:40:12 (")


def test_sem_pasta_nao_ha_backups(tmp_path):
    assert backup.listar(tmp_path / "empresa.json") == []


def test_sem_arquivo_nao_ha_o_que_copiar(tmp_path):
    with pytest.raises(ArquivoInvalido):
        backup.fazer_backup(tmp_path / "empresa.json")


def test_guarda_so_os_mais_recentes(arquivo):
    for minuto in range(5):
        backup.fazer_backup(arquivo, MANHA.replace(minute=minuto),
                            manter=3)
    assert [b.momento.minute for b in backup.listar(arquivo)] == [4, 3, 2]


def test_backup_do_dia_so_uma_vez_por_dia(arquivo):
    assert backup.backup_do_dia(arquivo, MANHA) is not None
    assert backup.backup_do_dia(arquivo, TARDE) is None
    assert backup.backup_do_dia(arquivo, AMANHA) is not None
    assert backup.backup_do_dia(arquivo.parent / "outro.json") is None


def test_restaurar_guarda_o_estado_de_agora(arquivo):
    antigo = backup.fazer_backup(arquivo, MANHA)
    salvar(Empresa("Nova Ltda"), arquivo)
    seguranca = backup.restaurar(antigo, arquivo, TARDE)
    assert carregar(arquivo).nome == "Antiga Ltda"
    assert carregar(seguranca.caminho).nome == "Nova Ltda"


def test_backup_estragado_nao_substitui_o_bom(arquivo):
    estragado = backup.fazer_backup(arquivo, MANHA)
    estragado.caminho.write_text("{ isto não é json", encoding="utf-8")
    with pytest.raises(ArquivoInvalido):
        backup.restaurar(estragado, arquivo, TARDE)
    assert carregar(arquivo).nome == "Antiga Ltda"
