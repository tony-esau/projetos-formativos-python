"""Fixtures compartilhadas pelos testes."""

from pathlib import Path

import pytest


@pytest.fixture
def origem(tmp_path: Path) -> Path:
    """Monta uma pasta de origem com arquivos de teste.

    Inclui uma subpasta e um nome com acento, para garantir que os
    caminhos relativos e a codificação funcionam.
    """
    pasta = tmp_path / "origem"
    (pasta / "documentos").mkdir(parents=True)
    (pasta / "notas.txt").write_text("primeira nota", encoding="utf-8")
    (pasta / "documentos" / "relatório.txt").write_text(
        "conteúdo do relatório", encoding="utf-8"
    )
    (pasta / "documentos" / "dados.bin").write_bytes(bytes(range(256)))
    return pasta
