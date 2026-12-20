"""Cópias de segurança do arquivo da empresa.

Cada backup é uma cópia do empresa.json com a data e a hora no nome,
numa pasta 'backups' ao lado dele. Na primeira entrada de cada dia, o
sistema faz um sozinho; o RH também pode fazer um na hora e restaurar
qualquer um deles. Ficam guardados os mais recentes; os antigos saem.
"""

import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from rh.armazenamento.json_empresa import carregar
from rh.excecoes import ArquivoInvalido

# Quantos backups ficam guardados; os mais antigos são apagados.
MANTER = 15
# 'empresa-17-12-2026-15h40m12s.json': dia, mês, ano e hora.
PADRAO = re.compile(r"empresa-(\d{2})-(\d{2})-(\d{4})-(\d{2})h(\d{2})m"
                    r"(\d{2})s\.json")


@dataclass(frozen=True)
class Backup:
    """Um arquivo de backup e o momento em que foi feito."""

    caminho: Path
    momento: datetime

    @property
    def tamanho(self) -> int:
        """O tamanho do arquivo, em bytes."""

        return self.caminho.stat().st_size

    def __str__(self) -> str:
        """'17/12/2026 às 15:40:12 (570 KB)'."""

        return (f"{self.momento:%d/%m/%Y} às {self.momento:%H:%M:%S} "
                f"({max(1, self.tamanho // 1024)} KB)")


def pasta_de_backups(arquivo: Path) -> Path:
    """A pasta 'backups' ao lado do arquivo da empresa."""

    return Path(arquivo).parent / "backups"


def nome_do_backup(momento: datetime) -> str:
    """'empresa-17-12-2026-15h40m12s.json'."""

    return f"empresa-{momento:%d-%m-%Y-%Hh%Mm%Ss}.json"


def listar(arquivo: Path) -> list[Backup]:
    """Os backups do arquivo, do mais novo para o mais antigo.

    Arquivos com outro nome na pasta são ignorados.
    """

    pasta = pasta_de_backups(arquivo)
    if not pasta.is_dir():
        return []
    backups = []
    for caminho in pasta.iterdir():
        achou = PADRAO.fullmatch(caminho.name)
        if achou:
            dia, mes, ano, hora, minuto, segundo = map(int, achou.groups())
            backups.append(Backup(caminho, datetime(ano, mes, dia, hora,
                                                    minuto, segundo)))
    return sorted(backups, key=lambda b: b.momento, reverse=True)


def fazer_backup(arquivo: Path, agora: datetime | None = None,
                 manter: int = MANTER) -> Backup:
    """Copia o arquivo para a pasta de backups e apaga os excedentes.

    copy2 copia também a data de modificação do arquivo original.
    """

    arquivo = Path(arquivo)
    if not arquivo.exists():
        raise ArquivoInvalido(f"Não há o que copiar: {arquivo} não existe.")
    agora = (agora or datetime.now()).replace(microsecond=0)
    pasta = pasta_de_backups(arquivo)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / nome_do_backup(agora)
    shutil.copy2(arquivo, destino)
    for antigo in listar(arquivo)[manter:]:
        antigo.caminho.unlink()
    return Backup(destino, agora)


def backup_do_dia(arquivo: Path, agora: datetime | None = None
                  ) -> Backup | None:
    """Faz um backup se ainda não houver nenhum de hoje.

    Devolve o backup novo, ou None se já havia um (ou se o arquivo
    ainda não existe).
    """

    agora = agora or datetime.now()
    if not Path(arquivo).exists():
        return None
    if any(b.momento.date() == agora.date() for b in listar(arquivo)):
        return None
    return fazer_backup(arquivo, agora)


def restaurar(backup: Backup, arquivo: Path,
              agora: datetime | None = None) -> Backup:
    """Volta o arquivo da empresa para o backup escolhido.

    Antes de trocar, confere se o backup abre (um arquivo estragado não
    substitui o bom) e guarda o estado de agora como mais um backup, para
    a restauração poder ser desfeita. Devolve esse backup de segurança.
    """

    carregar(backup.caminho)
    seguranca = fazer_backup(arquivo, agora)
    shutil.copy2(backup.caminho, arquivo)
    return seguranca
