"""Funções de texto usadas em buscas."""

import unicodedata


def normalizar(texto: str) -> str:
    """'  José ÁVILA ' vira 'jose avila': sem acento, minúsculo, sem
    espaços nas pontas.

    unicodedata.normalize("NFKD") separa a letra do acento ('é' vira
    'e' + acento), e o filtro joga fora os acentos (as marcas que
    combining() reconhece). casefold() é um lower() mais completo.
    """

    separado = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in separado
                         if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())
