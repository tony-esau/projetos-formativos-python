"""Testes do laço principal: divisão da linha, histórico e erros."""

import sys
from pathlib import Path

import pytest

from minishell import registro
from minishell.registro import ErroComando
from minishell.sessao import Sessao
from minishell.shell import Shell, dividir, expandir_historico


def test_dividir_respeita_aspas() -> None:
    """Nomes com espaço ficam juntos quando estão entre aspas."""
    assert dividir('ler "meu arquivo.txt"') == ["ler", "meu arquivo.txt"]
    assert dividir("ler 'outro nome.txt'") == ["ler", "outro nome.txt"]


def test_dividir_mantem_barras_do_windows() -> None:
    """As barras invertidas dos caminhos do Windows não somem."""
    assert dividir(r"ir C:\Users\tony") == ["ir", r"C:\Users\tony"]


def test_dividir_nao_trata_cerquilha_como_comentario() -> None:
    """O # faz parte do argumento."""
    assert dividir("buscar #notas") == ["buscar", "#notas"]


def test_aspas_sem_fechar() -> None:
    """Aspas abertas viram um erro com mensagem clara."""
    with pytest.raises(ErroComando, match="aspas"):
        dividir('ler "sem fim')


def test_expandir_historico() -> None:
    """!! repete o último comando e !N o de número N."""
    historico = ["onde", "ir projetos", "listar"]
    assert expandir_historico("!!", historico) == "listar"
    assert expandir_historico("!! -d", historico) == "listar -d"
    assert expandir_historico("!2", historico) == "ir projetos"
    assert expandir_historico("onde", historico) == "onde"


def test_expandir_historico_invalido() -> None:
    """Pedir algo que não está no histórico gera erro."""
    with pytest.raises(ErroComando, match="vazio"):
        expandir_historico("!!", [])
    with pytest.raises(ErroComando, match="Não há comando 9"):
        expandir_historico("!9", ["onde"])


def test_prompt_mostra_pasta_com_til(shell: Shell, sessao: Sessao) -> None:
    """Dentro da pasta inicial, o prompt usa ~."""
    assert shell.prompt().endswith("@mini:~$ ")
    sessao.mudar_para(sessao.inicio / "projetos")
    assert shell.prompt().endswith("@mini:~/projetos$ ")


def test_linha_vazia_nao_faz_nada(shell: Shell, sessao: Sessao) -> None:
    """Enter sem texto não entra no histórico."""
    assert shell.executar_linha("   ") is True
    assert sessao.historico == []


def test_erro_nao_derruba_o_shell(
    shell: Shell, capsys: pytest.CaptureFixture[str]
) -> None:
    """Um comando com erro mostra a mensagem e o shell continua."""
    assert shell.executar_linha("ir pasta_que_nao_existe") is True
    erros = capsys.readouterr().err
    assert erros.startswith("Erro: A pasta não existe")
    assert "Traceback" not in erros


def test_erro_inesperado_nao_derruba_o_shell(
    shell: Shell,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Até um erro de programação vira mensagem, sem fechar o shell."""

    def quebrado(sessao, args):
        """Simula um comando com defeito."""
        raise ZeroDivisionError("divisão por zero")

    monkeypatch.setitem(
        registro.COMANDOS, "onde", registro.Comando("onde", (), quebrado)
    )
    assert shell.executar_linha("onde") is True
    assert "Erro inesperado: divisão por zero" in capsys.readouterr().err


def test_sair_encerra(shell: Shell) -> None:
    """O comando sair faz executar_linha devolver False."""
    assert shell.executar_linha("sair") is False


def test_historico_fica_salvo(sessao: Sessao) -> None:
    """O histórico é gravado e volta ao abrir um terminal novo."""
    shell = Shell(sessao)
    shell.executar_linha("onde")
    shell.executar_linha("ir projetos")

    outra_sessao = Sessao(
        pasta_atual=sessao.inicio,
        inicio=sessao.inicio,
        pasta_dados=sessao.pasta_dados,
    )
    assert Shell(outra_sessao).sessao.historico == ["onde", "ir projetos"]


def test_repetir_comando_do_historico(
    shell: Shell, sessao: Sessao, capsys: pytest.CaptureFixture[str]
) -> None:
    """!! executa o último comando, mostra e guarda a versão expandida."""
    shell.executar_linha("ir projetos")
    shell.executar_linha("ir ..")
    shell.executar_linha("!1")
    assert sessao.pasta_atual == sessao.inicio / "projetos"
    assert sessao.historico[-1] == "ir projetos"
    assert "ir projetos" in capsys.readouterr().out


def test_comando_historico(
    shell: Shell, capsys: pytest.CaptureFixture[str]
) -> None:
    """O comando historico mostra as linhas numeradas."""
    shell.executar_linha("onde")
    shell.executar_linha("historico")
    saida = capsys.readouterr().out
    assert "1  onde" in saida
    assert "2  historico" in saida


def test_comando_externo_roda_na_pasta_atual(
    shell: Shell, sessao: Sessao, capfd: pytest.CaptureFixture[str]
) -> None:
    """Comandos fora da lista vão para o sistema, na pasta atual."""
    sessao.mudar_para(sessao.inicio / "projetos")
    codigo = 'import os; print(os.path.basename(os.getcwd()))'
    shell.executar_linha(f'"{sys.executable}" -c "{codigo}"')
    assert "projetos" in capfd.readouterr().out


def test_comando_desconhecido(
    shell: Shell, capfd: pytest.CaptureFixture[str]
) -> None:
    """Um comando que nem o sistema conhece gera uma mensagem clara."""
    assert shell.executar_linha("comando_que_nao_existe_123") is True
    assert "Comando desconhecido" in capfd.readouterr().err


def test_ajuda(shell: Shell, capsys: pytest.CaptureFixture[str]) -> None:
    """ajuda lista os comandos e ajuda COMANDO mostra a docstring."""
    shell.executar_linha("ajuda")
    lista = capsys.readouterr().out
    for nome in ["onde", "ir", "arvore", "buscar", "sair"]:
        assert f"  {nome} " in lista
    shell.executar_linha("ajuda ir")
    assert "ir ..          sobe uma pasta" in capsys.readouterr().out


def test_ajuda_de_comando_inexistente(
    shell: Shell, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pedir ajuda de um comando que não existe avisa o usuário."""
    shell.executar_linha("ajuda voar")
    assert 'O comando "voar" não existe' in capsys.readouterr().err


def test_area_de_teste_existe(area: Path) -> None:
    """Confere que a fixture montou a área de teste."""
    assert (area / "projetos" / "meu arquivo.txt").is_file()
