from datetime import datetime

import pytest

from interface import app, backups
from rh.armazenamento import backup
from rh.armazenamento.json_empresa import carregar, salvar
from rh.organizacao.empresa import Empresa


@pytest.fixture
def arquivo(tmp_path):
    caminho = tmp_path / "empresa.json"
    salvar(Empresa("Antiga Ltda"), caminho)
    return caminho


def test_fazer_agora(arquivo, capsys):
    backups.fazer_agora(arquivo)
    assert len(backup.listar(arquivo)) == 1
    assert "Backup feito" in capsys.readouterr().out


def test_mostrar_sem_backups(arquivo, capsys):
    backups.mostrar_backups(arquivo)
    assert "Ainda não há backups" in capsys.readouterr().out


def test_restaurar_pela_tela(digitar, arquivo):
    backup.fazer_backup(arquivo, datetime(2026, 12, 17, 9))
    salvar(Empresa("Nova Ltda"), arquivo)
    digitar("1", "s", "")        # o backup, confirma, Enter da pausa
    with pytest.raises(backups.DadosRestaurados):
        backups.restaurar(arquivo)
    assert carregar(arquivo).nome == "Antiga Ltda"


def test_desistir_de_restaurar(digitar, arquivo):
    backup.fazer_backup(arquivo, datetime(2026, 12, 17, 9))
    salvar(Empresa("Nova Ltda"), arquivo)
    digitar("1", "n")
    backups.restaurar(arquivo)
    assert carregar(arquivo).nome == "Nova Ltda"


def test_main_recarrega_depois_de_restaurar(arquivo, monkeypatch):
    """O main faz o backup do dia e, depois de uma restauração, entra de
    novo já com a empresa lida do arquivo."""

    vistas = []

    def entrar(empresa, salvar_tudo):
        """Entra duas vezes e depois sai (devolve None)."""

        vistas.append(empresa.nome)
        return object() if len(vistas) < 3 else None

    def abrir_menu(empresa, usuario, salvar_tudo, arquivo_):
        """Na primeira vez, troca o arquivo e avisa, como a tela faz."""

        if len(vistas) == 1:
            salvar(Empresa("Restaurada Ltda"), arquivo_)
            raise backups.DadosRestaurados()

    monkeypatch.setattr(app, "entrar", entrar)
    monkeypatch.setattr(app, "abrir_menu", abrir_menu)
    app.main(arquivo)
    assert vistas == ["Antiga Ltda", "Restaurada Ltda", "Restaurada Ltda"]
    assert len(backup.listar(arquivo)) == 1
