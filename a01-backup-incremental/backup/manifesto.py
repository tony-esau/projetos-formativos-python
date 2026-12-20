"""Leitura, gravação e comparação dos manifestos de cada versão.

O manifesto de uma versão é o retrato completo da origem naquele
momento. Ele lista todos os arquivos que existiam, mesmo os que não
foram copiados, e, para cada um, indica em qual versão o conteúdo
está guardado. Assim, a restauração só precisa ler um manifesto.

Formato do manifesto.json:

    {
      "versao": "2026-12-20_091500",
      "criado_em": "20/12/2026 09:15:00",
      "arquivos": {
        "notas.txt": {
          "hash": "a3f9...",
          "tamanho": 120,
          "modificado_em": "19/12/2026 18:02:11",
          "versao": "2026-12-20_091500"
        }
      },
      "removidos": ["antigo.txt"]
    }
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from backup.hashing import hash_arquivo

NOME_MANIFESTO = "manifesto.json"
FORMATO_DATA = "%d/%m/%Y %H:%M:%S"

# Um retrato associa o caminho relativo de cada arquivo aos seus dados
# (hash, tamanho e data de modificação).
Retrato = dict[str, dict]


@dataclass
class Diferencas:
    """Resultado da comparação entre o retrato anterior e o atual."""

    novos: list[str] = field(default_factory=list)
    alterados: list[str] = field(default_factory=list)
    inalterados: list[str] = field(default_factory=list)
    removidos: list[str] = field(default_factory=list)

    def para_copiar(self) -> list[str]:
        """Devolve os arquivos que precisam ser copiados nesta versão."""
        return sorted(self.novos + self.alterados)


def formatar_data(momento: datetime) -> str:
    """Formata uma data no padrão brasileiro dd/mm/aaaa hh:mm:ss."""
    return momento.strftime(FORMATO_DATA)


def montar_retrato(
    origem: Path,
    ignorar: Callable[[str], bool] | None = None,
    falhas: dict[str, str] | None = None,
) -> Retrato:
    """Percorre a origem e devolve o retrato de todos os arquivos.

    Os caminhos ficam relativos à origem e sempre com barras "/", para
    que o manifesto seja o mesmo no Windows e no Linux. A função
    ignorar, se for passada, recebe o caminho relativo e devolve True
    para os arquivos que devem ficar de fora.

    Um arquivo que não pode ser lido (sem permissão, por exemplo) fica
    fora do retrato. Se o dicionário falhas for passado, ele recebe o
    caminho desse arquivo e a mensagem do erro.
    """
    retrato: Retrato = {}
    for caminho in sorted(origem.rglob("*")):
        if not caminho.is_file():
            continue
        relativo = caminho.relative_to(origem).as_posix()
        if ignorar is not None and ignorar(relativo):
            continue
        try:
            info = caminho.stat()
            hash_ = hash_arquivo(caminho)
        except OSError as erro:
            if falhas is None:
                raise
            falhas[relativo] = str(erro)
            continue
        modificado = datetime.fromtimestamp(info.st_mtime)
        retrato[relativo] = {
            "hash": hash_,
            "tamanho": info.st_size,
            "modificado_em": formatar_data(modificado),
        }
    return retrato


def comparar(anterior: Retrato, atual: Retrato) -> Diferencas:
    """Compara dois retratos e separa os arquivos por situação.

    Novo: está no atual e não está no anterior. Alterado: está nos dois
    com hashes diferentes. Removido: está no anterior e não está no
    atual. Os caminhos de cada lista saem em ordem alfabética.
    """
    caminhos_anteriores = anterior.keys()
    caminhos_atuais = atual.keys()
    diferencas = Diferencas()
    diferencas.novos = sorted(caminhos_atuais - caminhos_anteriores)
    diferencas.removidos = sorted(caminhos_anteriores - caminhos_atuais)
    for caminho in sorted(caminhos_atuais & caminhos_anteriores):
        if atual[caminho]["hash"] != anterior[caminho]["hash"]:
            diferencas.alterados.append(caminho)
        else:
            diferencas.inalterados.append(caminho)
    return diferencas


def montar_manifesto(
    versao: str,
    retrato: Retrato,
    anterior: dict | None,
    diferencas: Diferencas,
    criado_em: datetime,
) -> dict:
    """Monta o manifesto da nova versão.

    Arquivos novos e alterados ficam guardados na própria versão nova.
    Arquivos inalterados continuam apontando para a versão em que o
    conteúdo já estava guardado, conforme o manifesto anterior.
    """
    arquivos_anteriores = anterior["arquivos"] if anterior else {}
    arquivos = {}
    for caminho, dados in retrato.items():
        if caminho in diferencas.inalterados:
            onde_esta = arquivos_anteriores[caminho]["versao"]
        else:
            onde_esta = versao
        arquivos[caminho] = {**dados, "versao": onde_esta}
    return {
        "versao": versao,
        "criado_em": formatar_data(criado_em),
        "arquivos": arquivos,
        "removidos": list(diferencas.removidos),
    }


def gravar_manifesto(pasta_versao: Path, manifesto: dict) -> None:
    """Grava o manifesto em JSON dentro da pasta da versão."""
    caminho = pasta_versao / NOME_MANIFESTO
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(manifesto, arquivo, ensure_ascii=False, indent=2)


def ler_manifesto(pasta_versao: Path) -> dict:
    """Lê o manifesto guardado na pasta de uma versão."""
    caminho = pasta_versao / NOME_MANIFESTO
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def listar_versoes(destino: Path) -> list[str]:
    """Devolve os nomes das versões do destino, da mais antiga à mais nova.

    Uma pasta só conta como versão se tiver um manifesto. Como os nomes
    seguem o formato AAAA-MM-DD_HHMMSS, a ordem alfabética já é a ordem
    cronológica.
    """
    if not destino.is_dir():
        return []
    return sorted(
        pasta.name
        for pasta in destino.iterdir()
        if (pasta / NOME_MANIFESTO).is_file()
    )


def ultimo_manifesto(destino: Path) -> dict | None:
    """Devolve o manifesto da versão mais recente, ou None se não houver."""
    versoes = listar_versoes(destino)
    if not versoes:
        return None
    return ler_manifesto(destino / versoes[-1])
