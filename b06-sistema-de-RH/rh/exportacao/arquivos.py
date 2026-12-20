"""Nomes de arquivo para os documentos gerados."""

import re
from datetime import date
from pathlib import Path

from rh.texto import normalizar


def slug(texto: str) -> str:
    """'Férias a vencer' vira 'ferias-a-vencer'.

    normalizar() tira os acentos e as maiúsculas; depois, tudo que não
    é letra nem número vira '-'.
    """

    return re.sub(r"[^a-z0-9]+", "-", normalizar(texto)).strip("-")


def com_data(texto: str, hoje: date, extensao: str) -> str:
    """'Painel de RH' e 17/12/2026 viram 'painel-de-rh-17-12-2026.xlsx'.

    A data vai no jeito brasileiro, com hífens no lugar das barras
    (barra não pode em nome de arquivo).
    """

    return f"{slug(texto)}-{hoje:%d-%m-%Y}.{extensao}"


def preparar(pasta: Path, nome: str) -> Path:
    """Cria a pasta, se faltar, e devolve o caminho do arquivo nela."""

    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta / nome
