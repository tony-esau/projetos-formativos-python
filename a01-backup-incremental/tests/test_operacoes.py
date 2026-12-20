"""Testes do backup incremental e da restauração."""

import logging
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from backup import manifesto as manifesto_mod
from backup.manifesto import (
    NOME_MANIFESTO,
    ler_manifesto,
    listar_versoes,
    montar_retrato,
)
from backup.operacoes import (
    ErroBackup,
    compactar_versao,
    executar_backup,
    restaurar,
)

INICIO = datetime(2026, 12, 20, 9, 0, 0)


def momento(minutos: int) -> datetime:
    """Devolve um momento alguns minutos depois de INICIO."""
    return INICIO + timedelta(minutes=minutos)


def hashes_da_pasta(pasta: Path) -> dict[str, str]:
    """Associa cada arquivo da pasta (caminho relativo) ao seu hash."""
    return {
        caminho: dados["hash"]
        for caminho, dados in montar_retrato(pasta).items()
    }


def arquivos_guardados(pasta_versao: Path) -> list[str]:
    """Lista os arquivos copiados para uma versão, sem o manifesto."""
    return sorted(
        caminho.relative_to(pasta_versao).as_posix()
        for caminho in pasta_versao.rglob("*")
        if caminho.is_file() and caminho.name != NOME_MANIFESTO
    )


@pytest.fixture
def destino(tmp_path: Path) -> Path:
    """Pasta de destino dos backups, fora da origem."""
    return tmp_path / "destino"


def test_backup_inicial_copia_tudo(origem: Path, destino: Path) -> None:
    """O primeiro backup copia todos os arquivos e grava o manifesto."""
    resultado = executar_backup(origem, destino, momento(0))

    assert resultado.versao == "2026-12-20_090000"
    assert len(resultado.copiados) == 3
    pasta = destino / resultado.versao
    assert arquivos_guardados(pasta) == sorted(montar_retrato(origem))
    assert (pasta / NOME_MANIFESTO).is_file()


def test_sem_mudancas_nao_copia_nada(origem: Path, destino: Path) -> None:
    """Rodar duas vezes seguidas sem mudanças copia zero arquivos."""
    executar_backup(origem, destino, momento(0))

    resultado = executar_backup(origem, destino, momento(1))

    assert resultado.versao is None
    assert resultado.copiados == []
    assert resultado.inalterados == 3
    assert len(listar_versoes(destino)) == 1


def test_alterar_um_arquivo_copia_so_ele(
    origem: Path, destino: Path
) -> None:
    """Alterar um único arquivo gera uma versão contendo só ele."""
    executar_backup(origem, destino, momento(0))
    (origem / "notas.txt").write_text("nota mudada", encoding="utf-8")

    resultado = executar_backup(origem, destino, momento(1))

    assert resultado.copiados == ["notas.txt"]
    assert arquivos_guardados(destino / resultado.versao) == ["notas.txt"]


def test_remocao_fica_registrada(origem: Path, destino: Path) -> None:
    """Remover um arquivo cria uma versão que registra a remoção."""
    executar_backup(origem, destino, momento(0))
    (origem / "notas.txt").unlink()

    resultado = executar_backup(origem, destino, momento(1))

    assert resultado.copiados == []
    assert resultado.removidos == ["notas.txt"]
    manifesto = ler_manifesto(destino / resultado.versao)
    assert manifesto["removidos"] == ["notas.txt"]
    assert "notas.txt" not in manifesto["arquivos"]


def test_ignorar_deixa_arquivos_de_fora(
    origem: Path, destino: Path
) -> None:
    """Arquivos ignorados não são copiados nem entram no manifesto."""
    resultado = executar_backup(
        origem, destino, momento(0), ignorar=lambda c: c.endswith(".bin")
    )
    assert "documentos/dados.bin" not in resultado.copiados
    manifesto = ler_manifesto(destino / resultado.versao)
    assert "documentos/dados.bin" not in manifesto["arquivos"]


def test_restaurar_reproduz_cada_versao(
    origem: Path, destino: Path, tmp_path: Path
) -> None:
    """A restauração dá hashes idênticos aos da origem em cada momento."""
    estado1 = hashes_da_pasta(origem)
    versao1 = executar_backup(origem, destino, momento(0)).versao

    (origem / "notas.txt").write_text("nota mudada", encoding="utf-8")
    (origem / "novo.txt").write_text("arquivo novo", encoding="utf-8")
    (origem / "documentos" / "dados.bin").unlink()
    estado2 = hashes_da_pasta(origem)
    versao2 = executar_backup(origem, destino, momento(1)).versao

    saida1 = tmp_path / "saida1"
    saida2 = tmp_path / "saida2"
    assert restaurar(destino, versao1, saida1) == len(estado1)
    assert restaurar(destino, versao2, saida2) == len(estado2)
    assert hashes_da_pasta(saida1) == estado1
    assert hashes_da_pasta(saida2) == estado2


def test_restaurar_versao_inexistente(
    destino: Path, tmp_path: Path
) -> None:
    """Pedir uma versão que não existe gera um erro claro."""
    with pytest.raises(ErroBackup, match="não existe"):
        restaurar(destino, "2000-01-01_000000", tmp_path / "saida")


def test_restaurar_em_pasta_nao_vazia(
    origem: Path, destino: Path, tmp_path: Path
) -> None:
    """A restauração não sobrescreve uma pasta que já tem arquivos."""
    versao = executar_backup(origem, destino, momento(0)).versao
    saida = tmp_path / "saida"
    saida.mkdir()
    (saida / "existente.txt").write_text("não apagar", encoding="utf-8")

    with pytest.raises(ErroBackup, match="não está vazia"):
        restaurar(destino, versao, saida)


def test_restaurar_detecta_arquivo_corrompido(
    origem: Path, destino: Path, tmp_path: Path
) -> None:
    """Se o arquivo guardado mudou, o hash denuncia na restauração."""
    versao = executar_backup(origem, destino, momento(0)).versao
    guardado = destino / versao / "notas.txt"
    guardado.write_text("conteúdo adulterado", encoding="utf-8")

    with pytest.raises(ErroBackup, match="corrompido"):
        restaurar(destino, versao, tmp_path / "saida")


def test_origem_inexistente(tmp_path: Path, destino: Path) -> None:
    """Uma origem que não existe gera um erro claro."""
    with pytest.raises(ErroBackup, match="não existe"):
        executar_backup(tmp_path / "nao_existe", destino)


def test_destino_dentro_da_origem(origem: Path) -> None:
    """O destino não pode ficar dentro da origem."""
    with pytest.raises(ErroBackup, match="dentro da pasta de origem"):
        executar_backup(origem, origem / "backups")


def test_versao_repetida(origem: Path, destino: Path) -> None:
    """Duas versões no mesmo segundo geram erro em vez de misturar."""
    executar_backup(origem, destino, momento(0))
    (origem / "notas.txt").write_text("nota mudada", encoding="utf-8")

    with pytest.raises(ErroBackup, match="já existe"):
        executar_backup(origem, destino, momento(0))


def test_arquivo_ilegivel_vira_falha(
    origem: Path, destino: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Um arquivo que não pode ser lido é registrado e não para o backup."""
    hash_original = manifesto_mod.hash_arquivo

    def hash_que_falha(caminho: Path) -> str:
        """Simula falta de permissão para ler o notas.txt."""
        if caminho.name == "notas.txt":
            raise PermissionError("Permissão negada")
        return hash_original(caminho)

    monkeypatch.setattr(manifesto_mod, "hash_arquivo", hash_que_falha)
    resultado = executar_backup(origem, destino, momento(0))

    assert "notas.txt" in resultado.falhas
    assert "notas.txt" not in resultado.copiados
    assert len(resultado.copiados) == 2


def test_ilegivel_com_backup_anterior_nao_vira_removido(
    origem: Path, destino: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Se já havia cópia, o arquivo ilegível continua na versão antiga."""
    versao1 = executar_backup(origem, destino, momento(0)).versao
    (origem / "novo.txt").write_text("novo", encoding="utf-8")
    hash_original = manifesto_mod.hash_arquivo

    def hash_que_falha(caminho: Path) -> str:
        """Simula que o notas.txt ficou bloqueado por outro programa."""
        if caminho.name == "notas.txt":
            raise PermissionError("Arquivo em uso")
        return hash_original(caminho)

    monkeypatch.setattr(manifesto_mod, "hash_arquivo", hash_que_falha)
    resultado = executar_backup(origem, destino, momento(1))

    assert resultado.removidos == []
    manifesto = ler_manifesto(destino / resultado.versao)
    assert manifesto["arquivos"]["notas.txt"]["versao"] == versao1


def test_compactar_versao_tem_o_estado_completo(
    origem: Path, destino: Path
) -> None:
    """O .zip da segunda versão traz todos os arquivos daquele momento."""
    executar_backup(origem, destino, momento(0))
    (origem / "notas.txt").write_text("nota mudada", encoding="utf-8")
    versao2 = executar_backup(origem, destino, momento(1)).versao

    caminho_zip = compactar_versao(destino, versao2)

    assert caminho_zip == destino / f"{versao2}.zip"
    with zipfile.ZipFile(caminho_zip) as arquivo_zip:
        nomes = sorted(arquivo_zip.namelist())
        assert nomes == sorted(
            list(montar_retrato(origem)) + [NOME_MANIFESTO]
        )
        assert arquivo_zip.read("notas.txt") == b"nota mudada"
    assert listar_versoes(destino) == [
        "2026-12-20_090000",
        versao2,
    ]


def test_log_registra_a_execucao(
    origem: Path, destino: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """O backup registra o início e o resumo da versão criada."""
    with caplog.at_level(logging.INFO, logger="backup"):
        executar_backup(origem, destino, momento(0))
    assert "Início do backup" in caplog.text
    assert "3 copiados" in caplog.text


def test_renomear_nao_copia_de_novo(origem: Path, destino: Path) -> None:
    """Renomear um arquivo cria uma versão sem nenhuma cópia."""
    executar_backup(origem, destino, momento(0))
    (origem / "notas.txt").rename(origem / "nota-final.txt")

    resultado = executar_backup(origem, destino, momento(1))

    assert resultado.versao is not None
    assert resultado.copiados == []
    assert resultado.renomeados == [("notas.txt", "nota-final.txt")]
    assert arquivos_guardados(destino / resultado.versao) == []


def test_renomear_varias_vezes_e_restaurar(
    origem: Path, destino: Path, tmp_path: Path
) -> None:
    """Renomeações em sequência continuam restaurando os hashes certos."""
    executar_backup(origem, destino, momento(0))
    (origem / "notas.txt").rename(origem / "b.txt")
    executar_backup(origem, destino, momento(1))
    (origem / "b.txt").rename(origem / "documentos" / "c.txt")
    (origem / "documentos" / "relatório.txt").write_text(
        "relatório revisado", encoding="utf-8"
    )
    estado3 = hashes_da_pasta(origem)
    versao3 = executar_backup(origem, destino, momento(2)).versao

    manifesto = ler_manifesto(destino / versao3)
    entrada = manifesto["arquivos"]["documentos/c.txt"]
    assert entrada["versao"] == "2026-12-20_090000"
    assert entrada["guardado_como"] == "notas.txt"

    saida = tmp_path / "saida"
    restaurar(destino, versao3, saida)
    assert hashes_da_pasta(saida) == estado3

    caminho_zip = compactar_versao(destino, versao3)
    with zipfile.ZipFile(caminho_zip) as arquivo_zip:
        assert arquivo_zip.read("documentos/c.txt") == b"primeira nota"
