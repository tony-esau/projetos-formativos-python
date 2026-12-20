"""Funções de formatação usadas por vários comandos."""

from datetime import datetime

FORMATO_DATA = "%d/%m/%Y %H:%M"
FORMATO_DATA_COMPLETA = "%d/%m/%Y %H:%M:%S"


def formatar_tamanho(quantidade: int) -> str:
    """Formata bytes em B, KB, MB ou GB, com vírgula decimal."""
    valor = float(quantidade)
    unidade = "B"
    for unidade in ["B", "KB", "MB", "GB", "TB"]:
        if valor < 1024 or unidade == "TB":
            break
        valor /= 1024
    if unidade == "B":
        return f"{quantidade} B"
    return f"{valor:.1f} {unidade}".replace(".", ",")


def formatar_data(timestamp: float, segundos: bool = False) -> str:
    """Formata um timestamp como dd/mm/aaaa hh:mm (ou com segundos)."""
    formato = FORMATO_DATA_COMPLETA if segundos else FORMATO_DATA
    return datetime.fromtimestamp(timestamp).strftime(formato)
