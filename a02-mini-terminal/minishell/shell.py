"""Laço principal do terminal: prompt, leitura da linha e histórico."""

import getpass
import re
import shlex
import sys
from pathlib import Path

import minishell.comandos  # noqa: F401  (registra os comandos)
from minishell.comandos.sistema import executar_externo
from minishell.registro import ErroComando, SairDoShell, buscar_comando
from minishell.sessao import Sessao

NOME_TERMINAL = "mini"
NOME_HISTORICO = "historico.txt"
# Quantas linhas do histórico são carregadas ao abrir o terminal.
LIMITE_HISTORICO = 1000


def dividir(linha: str) -> list[str]:
    """Quebra a linha em partes, respeitando aspas.

    'ler "meu arquivo.txt"' vira ['ler', 'meu arquivo.txt']. As barras
    invertidas são mantidas, para que caminhos do Windows como
    C:\\Users funcionem, e o # não é tratado como comentário.
    """
    analisador = shlex.shlex(linha, posix=True)
    analisador.whitespace_split = True
    analisador.escape = ""
    analisador.commenters = ""
    try:
        return list(analisador)
    except ValueError as erro:
        raise ErroComando("Há aspas abertas sem fechar.") from erro


def expandir_historico(linha: str, historico: list[str]) -> str:
    """Troca "!!" pelo último comando e "!N" pelo comando de número N.

    O que vier depois é mantido: "!! -d" repete o último comando
    acrescentando "-d".
    """
    if linha.startswith("!!"):
        if not historico:
            raise ErroComando("O histórico está vazio.")
        return historico[-1] + linha[2:]
    numero = re.match(r"!(\d+)", linha)
    if numero:
        indice = int(numero.group(1))
        if not 1 <= indice <= len(historico):
            raise ErroComando(f"Não há comando {indice} no histórico.")
        return historico[indice - 1] + linha[numero.end():]
    return linha


class Shell:
    """O terminal: lê linhas, executa comandos e guarda o histórico."""

    def __init__(self, sessao: Sessao) -> None:
        """Prepara o terminal e carrega o histórico salvo."""
        self.sessao = sessao
        self.arquivo_historico = sessao.pasta_dados / NOME_HISTORICO
        self.sessao.historico = self.carregar_historico()

    def carregar_historico(self) -> list[str]:
        """Lê as últimas linhas do histórico salvo em arquivo."""
        if not self.arquivo_historico.is_file():
            return []
        with open(self.arquivo_historico, encoding="utf-8") as arquivo:
            linhas = [linha.rstrip("\n") for linha in arquivo]
        return [linha for linha in linhas if linha][-LIMITE_HISTORICO:]

    def registrar_no_historico(self, linha: str) -> None:
        """Acrescenta a linha ao histórico da sessão e ao arquivo."""
        self.sessao.historico.append(linha)
        self.sessao.pasta_dados.mkdir(parents=True, exist_ok=True)
        with open(self.arquivo_historico, "a", encoding="utf-8") as arquivo:
            arquivo.write(linha + "\n")

    def prompt(self) -> str:
        """Monta o prompt no estilo usuario@mini:~/pasta$."""
        pasta = self.sessao.formatar(self.sessao.pasta_atual)
        return f"{getpass.getuser()}@{NOME_TERMINAL}:{pasta}$ "

    def executar_linha(self, linha: str) -> bool:
        """Executa uma linha digitada. Devolve False se for para sair.

        Nenhum erro de comando derruba o terminal: todos viram uma
        mensagem e o laço continua.
        """
        linha = linha.strip()
        if not linha:
            return True
        try:
            expandida = expandir_historico(linha, self.sessao.historico)
            if expandida != linha:
                print(expandida)
            self.registrar_no_historico(expandida)
            partes = dividir(expandida)
            if not partes:
                return True
            nome, args = partes[0], partes[1:]
            comando_ = buscar_comando(nome)
            if comando_ is None:
                executar_externo(self.sessao, expandida, nome)
            else:
                comando_.funcao(self.sessao, args)
        except SairDoShell:
            return False
        except ErroComando as erro:
            mostrar_erro(str(erro))
        except FileNotFoundError as erro:
            mostrar_erro(f"Não encontrado: {erro.filename or erro}")
        except PermissionError as erro:
            mostrar_erro(f"Sem permissão para acessar: {erro.filename}")
        except OSError as erro:
            mostrar_erro(erro.strerror or str(erro))
        except KeyboardInterrupt:
            print()
            mostrar_erro("Comando cancelado.")
        except Exception as erro:  # noqa: BLE001
            mostrar_erro(f"Erro inesperado: {erro}")
        return True

    def rodar(self) -> None:
        """Laço principal: mostra o prompt até o usuário sair.

        Ctrl+C cancela a linha atual; Ctrl+D (Linux) ou Ctrl+Z seguido de
        Enter (Windows) encerram, como o comando "sair".
        """
        print(f'Terminal {NOME_TERMINAL}. Digite "ajuda" para ver os '
              'comandos e "sair" para encerrar.')
        while True:
            try:
                linha = input(self.prompt())
            except KeyboardInterrupt:
                print()
                continue
            except EOFError:
                print()
                break
            if not self.executar_linha(linha):
                break
        print("Até mais!")


def mostrar_erro(mensagem: str) -> None:
    """Mostra uma mensagem de erro, sem traceback."""
    print(f"Erro: {mensagem}", file=sys.stderr)


def main() -> None:
    """Abre o terminal na pasta em que ele foi chamado."""
    try:
        import readline  # noqa: F401  (setas e histórico no Linux)
    except ImportError:
        pass
    Shell(Sessao(pasta_atual=Path.cwd())).rodar()
