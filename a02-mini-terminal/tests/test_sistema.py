"""Testes dos comandos do sistema, de &&, de > e dos apelidos."""

import sys
from pathlib import Path

from minishell.sessao import Sessao
from minishell.shell import Shell


# ------------------------------------------------------------- tamanho

def test_tamanho(shell: Shell, capsys) -> None:
    """tamanho lista do maior para o menor, com o total."""
    shell.executar_linha("tamanho")
    linhas = capsys.readouterr().out.splitlines()
    assert linhas[0].endswith("projetos/")
    assert "30 B" in linhas[0]
    assert linhas[-1].split()[:3] == ["47", "B", "total"]


def test_tamanho_pasta_vazia_e_arquivo(
    shell: Shell, area: Path, capsys
) -> None:
    """Pasta vazia é avisada e arquivo não é aceito."""
    (area / "vazia").mkdir()
    shell.executar_linha("tamanho vazia")
    assert "(pasta vazia)" in capsys.readouterr().out
    shell.executar_linha("tamanho relatório.md")
    assert "Não é uma pasta" in capsys.readouterr().err


# ------------------------------------------------------------- apelido

def test_criar_usar_e_remover_apelido(
    shell: Shell, sessao: Sessao, capsys
) -> None:
    """Um apelido roda o comando completo, com argumentos extras."""
    shell.executar_linha('apelido proj "ir projetos"')
    shell.executar_linha("proj")
    assert sessao.pasta_atual == sessao.inicio / "projetos"

    shell.executar_linha('apelido detalhes "listar -d"')
    shell.executar_linha("detalhes a01")
    assert "notas.txt" in capsys.readouterr().out

    shell.executar_linha("apelido")
    saida = capsys.readouterr().out
    assert "proj" in saida and "ir projetos" in saida

    shell.executar_linha("apelido -r proj")
    assert "proj" not in sessao.ler_apelidos()


def test_apelido_fica_salvo(sessao: Sessao) -> None:
    """Os apelidos continuam valendo em uma sessão nova."""
    Shell(sessao).executar_linha('apelido raiz "ir ~"')
    nova = Sessao(
        pasta_atual=sessao.inicio / "fotos",
        inicio=sessao.inicio,
        pasta_dados=sessao.pasta_dados,
    )
    Shell(nova).executar_linha("raiz")
    assert nova.pasta_atual == sessao.inicio


def test_apelido_nao_substitui_comando(shell: Shell, capsys) -> None:
    """Não dá para criar um apelido com o nome de um comando interno."""
    shell.executar_linha('apelido ler "listar"')
    assert "já é um comando" in capsys.readouterr().err


def test_apelido_sem_aspas(shell: Shell, capsys) -> None:
    """Esquecer as aspas no comando gera uma dica."""
    shell.executar_linha("apelido x listar -d")
    assert "com aspas" in capsys.readouterr().err


def test_apelido_que_cita_a_si_mesmo(
    shell: Shell, sessao: Sessao, capsys
) -> None:
    """Um apelido é expandido uma vez só, sem laço infinito."""
    sessao.gravar_apelidos({"volta": "volta"})
    assert shell.executar_linha("volta") is True


def test_apelido_com_encadeamento(shell: Shell, area: Path) -> None:
    """Um apelido pode conter &&."""
    shell.executar_linha('apelido novo "criarpasta nova && ir nova"')
    shell.executar_linha("novo")
    assert shell.sessao.pasta_atual == area / "nova"


# ------------------------------------------------------------------ &&

def test_encadear_comandos(shell: Shell, area: Path) -> None:
    """Os comandos ligados por && rodam em sequência."""
    shell.executar_linha("criarpasta saida && ir saida && criar a.txt")
    assert (area / "saida" / "a.txt").is_file()
    assert shell.sessao.pasta_atual == area / "saida"


def test_encadeamento_para_no_erro(shell: Shell, area: Path) -> None:
    """Se um comando falha, os seguintes não rodam."""
    shell.executar_linha("ir nao_existe && criar a.txt")
    assert not (area / "a.txt").exists()


def test_encadeamento_para_em_programa_com_erro(
    shell: Shell, area: Path
) -> None:
    """Um programa do sistema que termina com erro também interrompe."""
    shell.executar_linha(
        f'"{sys.executable}" -c "raise SystemExit(1)" && criar a.txt'
    )
    assert not (area / "a.txt").exists()


def test_sair_no_meio_do_encadeamento(shell: Shell) -> None:
    """sair dentro de um encadeamento encerra o terminal."""
    assert shell.executar_linha("onde && sair") is False


# ------------------------------------------------------------------- >

def test_redirecionar_comando_interno(shell: Shell, area: Path) -> None:
    """> grava a saída em arquivo e >> acrescenta no fim."""
    shell.executar_linha("ler relatório.md > copia.md")
    shell.executar_linha("ler relatório.md >> copia.md")
    texto = (area / "copia.md").read_text(encoding="utf-8")
    assert texto == "# Relatório\n# Relatório\n"


def test_redirecionar_nao_mostra_na_tela(shell: Shell, capsys) -> None:
    """Com >, a saída vai para o arquivo e não para a tela."""
    shell.executar_linha("onde > onde.txt")
    assert capsys.readouterr().out == ""


def test_erros_continuam_na_tela(shell: Shell, area: Path, capsys) -> None:
    """Mensagens de erro não vão para o arquivo."""
    shell.executar_linha("ler nada.txt > saida.txt")
    assert "Não existe" in capsys.readouterr().err
    assert (area / "saida.txt").read_text(encoding="utf-8") == ""


def test_redirecionar_programa_externo(shell: Shell, area: Path) -> None:
    """A saída de programas do sistema também pode ir para arquivo."""
    shell.executar_linha(
        f'"{sys.executable}" -c "print(42)" > numero.txt'
    )
    assert (area / "numero.txt").read_text().strip() == "42"


def test_redirecionar_para_pasta_inexistente(shell: Shell, capsys) -> None:
    """Se a pasta do arquivo de saída não existe, nada é executado."""
    shell.executar_linha("onde > nada/saida.txt")
    assert "A pasta não existe" in capsys.readouterr().err


def test_redirecionar_e_encadear(shell: Shell, area: Path) -> None:
    """> e && funcionam juntos."""
    shell.executar_linha(
        "listar > lista.txt && criarpasta copia && "
        "copiar lista.txt copia"
    )
    assert (area / "copia" / "lista.txt").is_file()
    assert "projetos/" in (area / "lista.txt").read_text(encoding="utf-8")
