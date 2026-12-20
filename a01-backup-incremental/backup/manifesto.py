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
        },
        "fotos/praia.jpg": {
          "hash": "77c1...",
          "tamanho": 5400,
          "modificado_em": "10/12/2026 14:30:00",
          "versao": "2026-12-18_143000",
          "guardado_como": "praia.jpg"
        }
      },
      "removidos": ["antigo.txt"],
      "renomeados": [{"de": "praia.jpg", "para": "fotos/praia.jpg"}]
    }

O campo "guardado_como" só aparece quando o arquivo foi renomeado ou
movido: o conteúdo continua guardado com o caminho antigo, na versão
indicada, e não é copiado de novo.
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

# Campos que vêm da origem e são repetidos em cada entrada do manifesto.
CAMPOS_DO_RETRATO = ("hash", "tamanho", "modificado_em")


@dataclass
class Diferencas:
    """Resultado da comparação entre o retrato anterior e o atual."""

    novos: list[str] = field(default_factory=list)
    alterados: list[str] = field(default_factory=list)
    inalterados: list[str] = field(default_factory=list)
    removidos: list[str] = field(default_factory=list)
    # Pares (caminho antigo, caminho novo) de arquivos com o mesmo
    # conteúdo que mudaram de nome ou de pasta.
    renomeados: list[tuple[str, str]] = field(default_factory=list)

    def para_copiar(self) -> list[str]:
        """Devolve os arquivos que precisam ser copiados nesta versão."""
        return sorted(self.novos + self.alterados)

    def houve_mudanca(self) -> bool:
        """Diz se há algo para registrar numa nova versão."""
        return bool(self.para_copiar() or self.removidos or self.renomeados)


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
    atual. Renomeado: um arquivo que sumiu de um caminho e apareceu em
    outro com o mesmo hash. Os caminhos saem em ordem alfabética.
    """
    caminhos_anteriores = anterior.keys()
    caminhos_atuais = atual.keys()
    diferencas = Diferencas()
    novos = sorted(caminhos_atuais - caminhos_anteriores)
    removidos = sorted(caminhos_anteriores - caminhos_atuais)
    diferencas.renomeados = detectar_renomeados(
        novos, removidos, anterior, atual
    )
    antigos_renomeados = {antigo for antigo, _ in diferencas.renomeados}
    novos_renomeados = {novo for _, novo in diferencas.renomeados}
    diferencas.novos = [c for c in novos if c not in novos_renomeados]
    diferencas.removidos = [
        c for c in removidos if c not in antigos_renomeados
    ]
    for caminho in sorted(caminhos_atuais & caminhos_anteriores):
        if atual[caminho]["hash"] != anterior[caminho]["hash"]:
            diferencas.alterados.append(caminho)
        else:
            diferencas.inalterados.append(caminho)
    return diferencas


def detectar_renomeados(
    novos: list[str],
    removidos: list[str],
    anterior: Retrato,
    atual: Retrato,
) -> list[tuple[str, str]]:
    """Forma pares (antigo, novo) de arquivos com o mesmo hash.

    Cada arquivo removido só pode formar par com um arquivo novo. Se
    houver dois removidos com o mesmo conteúdo, eles são usados em ordem
    alfabética.
    """
    removidos_por_hash: dict[str, list[str]] = {}
    for caminho in removidos:
        hash_ = anterior[caminho]["hash"]
        removidos_por_hash.setdefault(hash_, []).append(caminho)
    pares = []
    for caminho in novos:
        candidatos = removidos_por_hash.get(atual[caminho]["hash"])
        if candidatos:
            pares.append((candidatos.pop(0), caminho))
    return pares


def montar_manifesto(
    versao: str,
    retrato: Retrato,
    anterior: dict | None,
    diferencas: Diferencas,
    criado_em: datetime,
) -> dict:
    """Monta o manifesto da nova versão.

    Arquivos novos e alterados ficam guardados na própria versão nova.
    Arquivos inalterados continuam apontando para onde o conteúdo já
    estava guardado, conforme o manifesto anterior. Arquivos renomeados
    apontam para onde estava guardado o arquivo com o nome antigo.
    """
    arquivos_anteriores = anterior["arquivos"] if anterior else {}
    nome_antigo = {novo: antigo for antigo, novo in diferencas.renomeados}
    arquivos = {}
    for caminho, dados in retrato.items():
        entrada = {campo: dados[campo] for campo in CAMPOS_DO_RETRATO}
        if caminho in diferencas.inalterados:
            entrada.update(onde_esta_guardado(caminho, arquivos_anteriores))
        elif caminho in nome_antigo:
            entrada.update(
                onde_esta_guardado(nome_antigo[caminho], arquivos_anteriores)
            )
        else:
            entrada["versao"] = versao
        if entrada.get("guardado_como") == caminho:
            del entrada["guardado_como"]
        arquivos[caminho] = entrada
    return {
        "versao": versao,
        "criado_em": formatar_data(criado_em),
        "arquivos": arquivos,
        "removidos": list(diferencas.removidos),
        "renomeados": [
            {"de": antigo, "para": novo}
            for antigo, novo in diferencas.renomeados
        ],
    }


def onde_esta_guardado(caminho: str, arquivos_anteriores: dict) -> dict:
    """Devolve a versão e o caminho em que o conteúdo está guardado.

    O caminho guardado é o próprio caminho, a não ser que o arquivo já
    tenha sido renomeado antes (campo "guardado_como").
    """
    dados = arquivos_anteriores[caminho]
    return {
        "versao": dados["versao"],
        "guardado_como": dados.get("guardado_como", caminho),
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
