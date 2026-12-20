"""Testes dos comandos de arquivos e da lixeira."""

import hashlib
from pathlib import Path

import pytest

from minishell.sessao import Sessao
from minishell.shell import Shell


def responder(sessao: Sessao, resposta: str) -> list[str]:
    """Faz as perguntas de confirmação receberem sempre a mesma resposta.

    Devolve a lista em que as perguntas feitas são guardadas.
    """
    perguntas: list[str] = []

    def perguntar(pergunta: str) -> str:
        """Guarda a pergunta e devolve a resposta combinada."""
        perguntas.append(pergunta)
        return resposta

    sessao.perguntar = perguntar
    return perguntas


# ------------------------------------------------------------- listar

def test_listar(shell: Shell, capsys) -> None:
    """Pastas primeiro, com barra no fim, e depois os arquivos."""
    shell.executar_linha("listar")
    saida = capsys.readouterr().out
    assert saida.index("fotos/") < saida.index("projetos/")
    assert saida.index("projetos/") < saida.index("relatório.md")


def test_listar_com_detalhes(shell: Shell, capsys) -> None:
    """Com -d aparecem tipo, tamanho e data no formato brasileiro."""
    shell.executar_linha("listar -d projetos")
    saida = capsys.readouterr().out
    assert "pasta" in saida
    assert "16 B" in saida
    assert "meu arquivo.txt" in saida
    assert "2 itens" in saida
    data = saida.split("16 B")[1].split()[0]
    dia, mes, ano = data.split("/")
    assert len(dia) == 2 and len(mes) == 2 and len(ano) == 4


def test_listar_pasta_vazia(shell: Shell, area: Path, capsys) -> None:
    """Uma pasta vazia é avisada."""
    (area / "vazia").mkdir()
    shell.executar_linha("listar vazia")
    assert "(pasta vazia)" in capsys.readouterr().out


def test_listar_opcao_invalida(shell: Shell, capsys) -> None:
    """Uma opção que não existe é avisada."""
    shell.executar_linha("listar -x")
    assert "Opção desconhecida: -x" in capsys.readouterr().err


# ---------------------------------------------------------------- ler

def test_ler_com_aspas(shell: Shell, capsys) -> None:
    """ler funciona com nome entre aspas."""
    shell.executar_linha('ler "projetos/meu arquivo.txt"')
    assert capsys.readouterr().out == "linha 1\nlinha 2\n"


def test_ler_varios_arquivos(shell: Shell, capsys) -> None:
    """Com mais de um arquivo, cada um ganha um cabeçalho."""
    shell.executar_linha('ler relatório.md "projetos/meu arquivo.txt"')
    saida = capsys.readouterr().out
    assert "==> relatório.md <==" in saida
    assert "==> meu arquivo.txt <==" in saida


def test_ler_arquivo_latin1(shell: Shell, area: Path, capsys) -> None:
    """Arquivos antigos em Latin-1 também são lidos com acentos."""
    (area / "antigo.txt").write_bytes("ação".encode("latin-1"))
    shell.executar_linha("ler antigo.txt")
    assert capsys.readouterr().out == "ação"


def test_ler_binario(shell: Shell, area: Path, capsys) -> None:
    """Arquivos binários não são despejados na tela."""
    (area / "dados.bin").write_bytes(b"\0\1\2")
    shell.executar_linha("ler dados.bin")
    assert "binário" in capsys.readouterr().err


def test_ler_pasta_ou_inexistente(shell: Shell, capsys) -> None:
    """Ler uma pasta ou algo que não existe gera mensagem clara."""
    shell.executar_linha("ler projetos")
    assert "É uma pasta" in capsys.readouterr().err
    shell.executar_linha("ler nada.txt")
    assert "Não existe" in capsys.readouterr().err


# ----------------------------------------------------- criar e pastas

def test_criar(shell: Shell, area: Path) -> None:
    """criar faz arquivos vazios, um ou vários."""
    shell.executar_linha('criar a.txt "b c.txt"')
    assert (area / "a.txt").read_text() == ""
    assert (area / "b c.txt").is_file()


def test_criar_nao_apaga_conteudo(shell: Shell, area: Path) -> None:
    """criar em um arquivo existente não mexe no conteúdo."""
    shell.executar_linha("criar relatório.md")
    conteudo = (area / "relatório.md").read_text(encoding="utf-8")
    assert conteudo == "# Relatório\n"


def test_criarpasta(shell: Shell, area: Path, capsys) -> None:
    """criarpasta cria as pastas intermediárias e avisa se já existe."""
    shell.executar_linha("criarpasta novo/dados/brutos")
    assert (area / "novo" / "dados" / "brutos").is_dir()
    shell.executar_linha("criarpasta novo")
    assert "Já existe" in capsys.readouterr().err


# ---------------------------------------------------- copiar e mover

def test_copiar_arquivo(shell: Shell, area: Path) -> None:
    """Copiar com outro nome e para dentro de uma pasta."""
    shell.executar_linha("copiar relatório.md copia.md")
    shell.executar_linha("copiar relatório.md fotos")
    assert (area / "copia.md").read_text(encoding="utf-8") == "# Relatório\n"
    assert (area / "fotos" / "relatório.md").is_file()
    assert (area / "relatório.md").is_file()


def test_copiar_pasta(shell: Shell, area: Path) -> None:
    """Pastas são copiadas com todo o conteúdo."""
    shell.executar_linha("copiar projetos projetos-backup")
    assert (area / "projetos-backup" / "a01" / "notas.txt").is_file()


def test_copiar_pede_para_substituir(
    shell: Shell, sessao: Sessao, area: Path
) -> None:
    """Sem confirmação, o arquivo existente não é substituído."""
    (area / "copia.md").write_text("antigo", encoding="utf-8")
    perguntas = responder(sessao, "n")
    shell.executar_linha("copiar relatório.md copia.md")
    assert len(perguntas) == 1
    assert (area / "copia.md").read_text(encoding="utf-8") == "antigo"
    responder(sessao, "s")
    shell.executar_linha("copiar relatório.md copia.md")
    assert (area / "copia.md").read_text(encoding="utf-8") == "# Relatório\n"


def test_copiar_pasta_para_dentro_dela(shell: Shell, capsys) -> None:
    """Uma pasta não pode ser copiada para dentro de si mesma."""
    shell.executar_linha("copiar projetos projetos/a01")
    assert "dentro dela mesma" in capsys.readouterr().err


def test_mover_e_renomear(shell: Shell, area: Path) -> None:
    """mover renomeia e também leva para outra pasta."""
    shell.executar_linha("mover relatório.md resumo.md")
    assert not (area / "relatório.md").exists()
    assert (area / "resumo.md").is_file()
    shell.executar_linha("mover resumo.md projetos")
    assert (area / "projetos" / "resumo.md").is_file()


def test_mover_argumentos_errados(shell: Shell, capsys) -> None:
    """Faltando o destino, o comando explica o uso."""
    shell.executar_linha("mover relatório.md")
    assert "Use: mover ORIGEM DESTINO" in capsys.readouterr().err


# --------------------------------------------------- apagar e lixeira

def test_apagar_sem_confirmar_nao_apaga(
    shell: Shell, sessao: Sessao, area: Path
) -> None:
    """Sem um "s", nada é apagado."""
    for resposta in ["", "n", "nao", "talvez"]:
        responder(sessao, resposta)
        shell.executar_linha("apagar relatório.md")
        assert (area / "relatório.md").is_file()


def test_apagar_vai_para_lixeira_e_recupera(
    shell: Shell, sessao: Sessao, area: Path, capsys
) -> None:
    """Apagar move para a lixeira e recuperar traz de volta."""
    responder(sessao, "s")
    shell.executar_linha("apagar relatório.md")
    assert not (area / "relatório.md").exists()

    shell.executar_linha("lixeira")
    saida = capsys.readouterr().out
    assert "relatório.md" in saida
    assert "(de ~)" in saida

    shell.executar_linha("recuperar 1")
    assert (area / "relatório.md").read_text(encoding="utf-8") == (
        "# Relatório\n"
    )
    shell.executar_linha("lixeira")
    assert "vazia" in capsys.readouterr().out


def test_apagar_pasta_precisa_de_r(
    shell: Shell, sessao: Sessao, area: Path, capsys
) -> None:
    """Pastas só são apagadas com -r."""
    responder(sessao, "s")
    shell.executar_linha("apagar projetos")
    assert "Use: apagar -r" in capsys.readouterr().err
    assert (area / "projetos").is_dir()
    shell.executar_linha("apagar -r projetos")
    assert not (area / "projetos").exists()
    shell.executar_linha("recuperar projetos")
    assert (area / "projetos" / "a01" / "notas.txt").is_file()


def test_apagar_pasta_atual(
    shell: Shell, sessao: Sessao, capsys
) -> None:
    """Não dá para apagar a pasta atual nem as que estão acima dela."""
    responder(sessao, "s")
    shell.executar_linha("ir projetos")
    shell.executar_linha("apagar -r ..")
    assert "pasta em que você está" in capsys.readouterr().err


def test_recuperar_com_conflito(
    shell: Shell, sessao: Sessao, area: Path, capsys
) -> None:
    """Se já existe algo no lugar original, nada é sobrescrito."""
    responder(sessao, "s")
    shell.executar_linha("apagar relatório.md")
    (area / "relatório.md").write_text("novo", encoding="utf-8")
    shell.executar_linha("recuperar relatório.md")
    assert "Já existe" in capsys.readouterr().err
    assert (area / "relatório.md").read_text(encoding="utf-8") == "novo"


def test_recuperar_inexistente(shell: Shell, capsys) -> None:
    """Pedir algo que não está na lixeira avisa o usuário."""
    shell.executar_linha("recuperar 7")
    assert "não está na lixeira" in capsys.readouterr().err


def test_esvaziar(
    shell: Shell, sessao: Sessao, area: Path, capsys
) -> None:
    """esvaziar pede confirmação e apaga de vez."""
    responder(sessao, "s")
    shell.executar_linha("apagar relatório.md")
    responder(sessao, "n")
    shell.executar_linha("esvaziar")
    shell.executar_linha("lixeira")
    assert "relatório.md" in capsys.readouterr().out
    responder(sessao, "sim")
    shell.executar_linha("esvaziar")
    shell.executar_linha("lixeira")
    assert "vazia" in capsys.readouterr().out
    assert not (sessao.pasta_dados / "lixeira" / "itens").exists()


# ------------------------------------------------ info, hash, procurar

def test_info_arquivo(shell: Shell, capsys) -> None:
    """info mostra tipo, tamanho e datas."""
    shell.executar_linha("info relatório.md")
    saida = capsys.readouterr().out
    assert "arquivo (.md)" in saida
    assert "13 B (13 bytes)" in saida
    assert "Modificado:" in saida


def test_info_pasta(shell: Shell, capsys) -> None:
    """Para pastas, mostra o tamanho total e quantos itens há dentro."""
    shell.executar_linha("info projetos")
    saida = capsys.readouterr().out
    assert "pasta (2 itens dentro)" in saida
    assert "30 B" in saida


def test_hash(shell: Shell, area: Path, capsys) -> None:
    """hash bate com o hashlib, nos três algoritmos."""
    conteudo = (area / "relatório.md").read_bytes()
    shell.executar_linha("hash relatório.md")
    assert hashlib.sha256(conteudo).hexdigest() in capsys.readouterr().out
    shell.executar_linha("hash relatório.md md5")
    assert hashlib.md5(conteudo).hexdigest() in capsys.readouterr().out
    shell.executar_linha("hash relatório.md crc")
    assert "Algoritmo desconhecido" in capsys.readouterr().err


def test_procurar(shell: Shell, capsys) -> None:
    """procurar mostra arquivo, linha e conteúdo, sem diferenciar
    maiúsculas."""
    shell.executar_linha('procurar "LINHA 2"')
    saida = capsys.readouterr().out
    assert "projetos/meu arquivo.txt:2: linha 2" in saida
    assert "1 linhas encontradas." in saida


def test_procurar_pula_binarios_e_pastas_ignoradas(
    shell: Shell, area: Path, capsys
) -> None:
    """Arquivos binários e pastas como .venv ficam de fora."""
    (area / ".venv").mkdir()
    (area / ".venv" / "lib.py").write_text("segredo", encoding="utf-8")
    (area / "bin.dat").write_bytes(b"\0segredo")
    shell.executar_linha("procurar segredo")
    assert "Nada encontrado." in capsys.readouterr().out


@pytest.mark.parametrize("comando", ["ler", "criar", "criarpasta",
                                     "info", "hash", "procurar",
                                     "recuperar", "apagar"])
def test_comandos_sem_argumento(shell: Shell, comando: str, capsys) -> None:
    """Cada comando sem o argumento obrigatório explica o uso."""
    assert shell.executar_linha(comando) is True
    assert capsys.readouterr().err.startswith("Erro: ")


def test_procurar_nao_mostra_o_historico(
    shell: Shell, sessao: Sessao, area: Path, capsys
) -> None:
    """Com os dados do terminal dentro da área, o histórico é pulado."""
    sessao.pasta_dados = area / ".mini"
    shell.arquivo_historico = sessao.pasta_dados / "historico.txt"
    shell.executar_linha("procurar xyz")
    shell.executar_linha("procurar xyz")
    assert "Nada encontrado." in capsys.readouterr().out
