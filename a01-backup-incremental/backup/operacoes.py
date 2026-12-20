"""Operações principais: executar um backup, restaurar e compactar."""

import logging
import shutil
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from backup.hashing import hash_arquivo
from backup.manifesto import (
    NOME_MANIFESTO,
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

log = logging.getLogger("backup")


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
    renomeados: list[tuple[str, str]] = field(default_factory=list)
    inalterados: int = 0
    bytes_copiados: int = 0
    falhas: dict[str, str] = field(default_factory=dict)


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


def manter_falhas_da_versao_anterior(
    retrato: dict, falhas: dict[str, str], arquivos_anteriores: dict
) -> None:
    """Mantém no retrato os arquivos ilegíveis que já tinham backup.

    Sem isso, um arquivo que não pôde ser lido agora (bloqueado por
    outro programa, por exemplo) seria tratado como removido. Com isso,
    ele continua apontando para a cópia da versão anterior.
    """
    for caminho in falhas:
        if caminho in arquivos_anteriores:
            retrato[caminho] = dict(arquivos_anteriores[caminho])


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
    log.info("Início do backup: origem=%s destino=%s", origem, destino)

    anterior = ultimo_manifesto(destino)
    arquivos_anteriores = anterior["arquivos"] if anterior else {}
    falhas: dict[str, str] = {}
    retrato = montar_retrato(origem, ignorar, falhas)
    for caminho, mensagem in falhas.items():
        log.warning("Arquivo não lido: %s (%s)", caminho, mensagem)
    manter_falhas_da_versao_anterior(retrato, falhas, arquivos_anteriores)
    diferencas = comparar(arquivos_anteriores, retrato)

    resultado = ResultadoBackup(
        versao=None,
        removidos=diferencas.removidos,
        renomeados=diferencas.renomeados,
        inalterados=len(diferencas.inalterados),
        falhas=falhas,
    )
    if not diferencas.houve_mudanca():
        log.info("Nada mudou. Nenhuma versão criada.")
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
    log.info(
        "Versão %s criada: %d copiados, %d inalterados, %d removidos, "
        "%d renomeados, %d não lidos",
        versao,
        len(resultado.copiados),
        resultado.inalterados,
        len(resultado.removidos),
        len(resultado.renomeados),
        len(falhas),
    )
    return resultado


def arquivo_guardado(destino: Path, caminho: str, dados: dict) -> Path:
    """Devolve onde está guardado o conteúdo de um arquivo do manifesto.

    Se o arquivo foi renomeado, o conteúdo continua guardado com o
    caminho antigo (campo "guardado_como"). Gera ErroBackup se o arquivo
    tiver sumido da pasta do backup.
    """
    guardado = destino / dados["versao"] / dados.get("guardado_como", caminho)
    if not guardado.is_file():
        raise ErroBackup(
            f"Arquivo ausente no backup: {caminho} "
            f"(versão {dados['versao']})"
        )
    return guardado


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

    log.info("Início da restauração: versão=%s saída=%s", versao, saida)
    manifesto = ler_manifesto(destino / versao)
    saida.mkdir(parents=True, exist_ok=True)

    for caminho, dados in manifesto["arquivos"].items():
        guardado = arquivo_guardado(destino, caminho, dados)
        restaurado = saida / caminho
        copiar_arquivo(guardado, restaurado)
        if hash_arquivo(restaurado) != dados["hash"]:
            raise ErroBackup(
                f"O arquivo {caminho} está corrompido no backup "
                "(o hash não confere)."
            )
    quantidade = len(manifesto["arquivos"])
    log.info("Versão %s restaurada: %d arquivos", versao, quantidade)
    return quantidade


def compactar_versao(destino: Path, versao: str) -> Path:
    """Gera um .zip com o estado completo de uma versão.

    O .zip fica no destino, ao lado da pasta da versão, e contém todos
    os arquivos daquele momento (não só os copiados nela), mais o
    manifesto. Assim, ele pode ser aberto em qualquer computador, sem
    depender das outras versões. Os arquivos são gravados no .zip um de
    cada vez, sem carregar arquivos grandes inteiros na memória.
    """
    manifesto = ler_manifesto(destino / versao)
    caminho_zip = destino / f"{versao}.zip"
    with zipfile.ZipFile(
        caminho_zip, "w", compression=zipfile.ZIP_DEFLATED
    ) as arquivo_zip:
        for caminho, dados in manifesto["arquivos"].items():
            guardado = arquivo_guardado(destino, caminho, dados)
            arquivo_zip.write(guardado, arcname=caminho)
        arquivo_zip.write(destino / versao / NOME_MANIFESTO, NOME_MANIFESTO)
    log.info("Versão %s compactada em %s", versao, caminho_zip)
    return caminho_zip
