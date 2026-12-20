"""Cálculo do hash SHA-256 de arquivos."""

import hashlib
from pathlib import Path

# Tamanho de cada bloco lido do disco: 64 KB.
TAMANHO_BLOCO = 64 * 1024


def hash_arquivo(caminho: Path) -> str:
    """Devolve o hash SHA-256 do arquivo, lendo-o em blocos.

    A leitura em blocos evita carregar arquivos grandes inteiros na
    memória: só um bloco de TAMANHO_BLOCO bytes fica na memória por vez.
    """
    calculadora = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        while True:
            bloco = arquivo.read(TAMANHO_BLOCO)
            if not bloco:
                break
            calculadora.update(bloco)
    return calculadora.hexdigest()
