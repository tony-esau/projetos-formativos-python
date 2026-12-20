"""Operações principais: executar um backup e restaurar uma versão."""

import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from backup.hashing import hash_arquivo
from backup.manifesto import (
    comparar,
    gravar_manifesto,
    ler_manifesto,
    listar_versoes,
    montar_manifesto,
    montar_retrato,
    ultimo_manifesto,
)

# Formato do nome da pasta de cada versão. Com ano, mês e dia nessa
# ordem, a ordem alfabética das pastas é a ordem cronológica.
FORMATO_VERSAO = "%Y-%m-%d_%H%M%S"


class ErroBackup(Exception):
    """Erro esperado durante o backup ou a restauração.

    A mensagem é escrita para ser mostrada diretamente ao usuário.
    """


@dataclass
class ResultadoBackup:
    """Resumo do que aconteceu em uma execução do backup."""

    versao: str | None
    copiados: list[str] = field(default_factory=list)
    removidos: list[str] = field(default_factory=list)
    inalterados: int = 0
    bytes_copiados: int = 0


def nome_da_versao(momento: datetime) -> str:
    """Gera o nome da pasta da versão, no formato AAAA-MM-DD_HHMMSS."""
    return momento.strftime(FORMATO_VERSAO)


def validar_pastas(origem: Path, destino: Path) -> None:
    """Confere se a origem existe e se o destino está fora dela.

    Se o destino ficasse dentro da origem, cada backup copiaria também
    os backups anteriores.
    """
    if not origem.is_dir():
        raise ErroBackup(f"A pasta de origem não existe: {origem}")
    origem_real = origem.resolve()
    destino_real = destino.resolve()
    if destino_real == origem_real or destino_real.is_relative_to(
        origem_real
    ):
        raise ErroBackup(
            "O destino não pode ficar dentro da pasta de origem."
        )


def copiar_arquivo(origem: Path, destino: Path) -> None:
    """Copia um arquivo criando as pastas que faltarem no caminho.

    O copy2 preserva também a data de modificação do arquivo.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origem, destino)


def executar_backup(
    origem: Path,
    destino: Path,
    momento: datetime | None = None,
    ignorar: Callable[[str], bool] | None = None,
) -> ResultadoBackup:
    """Faz um backup incremental da origem para o destino.

    Copia só os arquivos novos ou alterados desde a última versão. Se
    nada mudou, nenhuma versão é criada e o resultado vem com versao
    igual a None. O manifesto é gravado por último: se o backup for
    interrompido no meio, a pasta fica sem manifesto e não é tratada
    como versão.
    """
    validar_pastas(origem, destino)
    momento = momento or datetime.now()

    anterior = ultimo_manifesto(destino)
    arquivos_anteriores = anterior["arquivos"] if anterior else {}
    retrato = montar_retrato(origem, ignorar)
    diferencas = comparar(arquivos_anteriores, retrato)

    resultado = ResultadoBackup(
        versao=None,
        removidos=diferencas.removidos,
        inalterados=len(diferencas.inalterados),
    )
    if not diferencas.para_copiar() and not diferencas.removidos:
        return resultado

    versao = nome_da_versao(momento)
    pasta_versao = destino / versao
    if pasta_versao.exists():
        raise ErroBackup(f"A versão {versao} já existe no destino.")
    pasta_versao.mkdir(parents=True)

    for caminho in diferencas.para_copiar():
        copiar_arquivo(origem / caminho, pasta_versao / caminho)
        resultado.copiados.append(caminho)
        resultado.bytes_copiados += retrato[caminho]["tamanho"]

    manifesto = montar_manifesto(
        versao, retrato, anterior, diferencas, momento
    )
    gravar_manifesto(pasta_versao, manifesto)
    resultado.versao = versao
    return resultado


def restaurar(destino: Path, versao: str, saida: Path) -> int:
    """Reconstrói em saida o estado da origem naquela versão.

    Cada arquivo é buscado na versão em que o conteúdo foi guardado,
    conforme o manifesto. Depois de copiado, o hash é conferido. Devolve
    quantos arquivos foram restaurados.
    """
    if versao not in listar_versoes(destino):
        raise ErroBackup(f"A versão {versao} não existe em {destino}.")
    if saida.exists() and any(saida.iterdir()):
        raise ErroBackup(f"A pasta de saída não está vazia: {saida}")

    manifesto = ler_manifesto(destino / versao)
    saida.mkdir(parents=True, exist_ok=True)

    for caminho, dados in manifesto["arquivos"].items():
        guardado = destino / dados["versao"] / caminho
        if not guardado.is_file():
            raise ErroBackup(
                f"Arquivo ausente no backup: {caminho} "
                f"(versão {dados['versao']})"
            )
        restaurado = saida / caminho
        copiar_arquivo(guardado, restaurado)
        if hash_arquivo(restaurado) != dados["hash"]:
            raise ErroBackup(
                f"O arquivo {caminho} está corrompido no backup "
                "(o hash não confere)."
            )
    return len(manifesto["arquivos"])
