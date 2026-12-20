"""Testes da interface de linha de comando."""

import subprocess
import sys
from pathlib import Path

import pytest

from backup.cli import formatar_tamanho, main
from backup.manifesto import listar_versoes

RAIZ_DO_PROJETO = Path(__file__).resolve().parent.parent


def test_formatar_tamanho() -> None:
    """Os tamanhos saem na unidade certa, com vírgula decimal."""
    assert formatar_tamanho(0) == "0 B"
    assert formatar_tamanho(900) == "900 B"
    assert formatar_tamanho(1536) == "1,5 KB"
    assert formatar_tamanho(5 * 1024 * 1024) == "5,0 MB"
    assert formatar_tamanho(3 * 1024**4) == "3072,0 GB"


def test_ajuda_mostra_os_subcomandos() -> None:
    """python -m backup --help lista os três subcomandos."""
    processo = subprocess.run(
        [sys.executable, "-m", "backup", "--help"],
        cwd=RAIZ_DO_PROJETO,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert processo.returncode == 0
    for comando in ["executar", "listar", "restaurar"]:
        assert comando in processo.stdout


def test_sem_subcomando_da_erro_de_uso(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Chamar sem subcomando mostra o uso e sai com código 2."""
    with pytest.raises(SystemExit) as saida:
        main([])
    assert saida.value.code == 2


def test_fluxo_completo(
    origem: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Executar, executar de novo, listar e restaurar a última versão."""
    destino = tmp_path / "destino"

    assert main(["executar", str(origem), str(destino)]) == 0
    assert "Copiados:    3 arquivos" in capsys.readouterr().out

    assert main(["executar", str(origem), str(destino)]) == 0
    assert "Nada mudou" in capsys.readouterr().out

    assert main(["listar", str(destino)]) == 0
    saida_listar = capsys.readouterr().out
    assert listar_versoes(destino)[0] in saida_listar
    assert "3 arquivos" in saida_listar

    saida = tmp_path / "restaurado"
    assert main(["restaurar", str(destino), "ultima", str(saida)]) == 0
    assert "3 arquivos" in capsys.readouterr().out
    assert (saida / "notas.txt").read_text(encoding="utf-8") == (
        "primeira nota"
    )


def test_listar_destino_vazio(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Listar um destino sem versões avisa em vez de quebrar."""
    assert main(["listar", str(tmp_path)]) == 0
    assert "Nenhuma versão" in capsys.readouterr().out


def test_erro_vira_mensagem_sem_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Uma origem inexistente dá código 1 e uma mensagem clara."""
    codigo = main(
        ["executar", str(tmp_path / "nao_existe"), str(tmp_path / "d")]
    )
    erros = capsys.readouterr().err
    assert codigo == 1
    assert erros.startswith("Erro: A pasta de origem não existe")
    assert "Traceback" not in erros


def test_restaurar_ultima_sem_versoes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pedir a última versão de um destino vazio dá erro claro."""
    codigo = main(
        ["restaurar", str(tmp_path), "ultima", str(tmp_path / "s")]
    )
    assert codigo == 1
    assert "Nenhuma versão" in capsys.readouterr().err


def test_backupignore_e_compactar(
    origem: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """O .backupignore é respeitado e --compactar gera o .zip."""
    (origem / ".backupignore").write_text("*.bin\n", encoding="utf-8")
    destino = tmp_path / "destino"

    codigo = main(["executar", str(origem), str(destino), "--compactar"])

    assert codigo == 0
    saida = capsys.readouterr().out
    assert "Compactado:" in saida
    versao = listar_versoes(destino)[0]
    assert (destino / f"{versao}.zip").is_file()
    assert not (destino / versao / "documentos" / "dados.bin").exists()


def test_log_fica_no_destino(
    origem: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Cada execução fica registrada no backup.log do destino."""
    destino = tmp_path / "destino"
    main(["executar", str(origem), str(destino)])
    main(["executar", str(origem), str(destino)])

    texto = (destino / "backup.log").read_text(encoding="utf-8")
    assert texto.count("Início do backup") == 2
    assert "Nada mudou" in texto


def test_destino_dentro_da_origem_nao_cria_pasta(
    origem: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """O erro aparece antes de criar qualquer coisa dentro da origem."""
    codigo = main(["executar", str(origem), str(origem / "backups")])
    assert codigo == 1
    assert not (origem / "backups").exists()
