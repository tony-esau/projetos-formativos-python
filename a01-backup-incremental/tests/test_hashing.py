"""Testes do cálculo de hash."""

import hashlib
from pathlib import Path

from backup.hashing import TAMANHO_BLOCO, hash_arquivo


def test_hash_de_conteudo_conhecido(tmp_path: Path) -> None:
    """O hash bate com o calculado direto pelo hashlib."""
    arquivo = tmp_path / "a.txt"
    arquivo.write_bytes(b"abc")
    esperado = hashlib.sha256(b"abc").hexdigest()
    assert hash_arquivo(arquivo) == esperado


def test_arquivo_vazio(tmp_path: Path) -> None:
    """Um arquivo vazio tem o hash de zero bytes."""
    arquivo = tmp_path / "vazio.txt"
    arquivo.write_bytes(b"")
    assert hash_arquivo(arquivo) == hashlib.sha256(b"").hexdigest()


def test_arquivo_maior_que_um_bloco(tmp_path: Path) -> None:
    """A leitura em blocos dá o mesmo hash que a leitura de uma vez."""
    conteudo = b"x" * (TAMANHO_BLOCO * 3 + 123)
    arquivo = tmp_path / "grande.bin"
    arquivo.write_bytes(conteudo)
    assert hash_arquivo(arquivo) == hashlib.sha256(conteudo).hexdigest()


def test_mudar_um_byte_muda_o_hash(tmp_path: Path) -> None:
    """Dois arquivos que diferem em um byte têm hashes diferentes."""
    primeiro = tmp_path / "1.txt"
    segundo = tmp_path / "2.txt"
    primeiro.write_bytes(b"backup")
    segundo.write_bytes(b"backuq")
    assert hash_arquivo(primeiro) != hash_arquivo(segundo)
