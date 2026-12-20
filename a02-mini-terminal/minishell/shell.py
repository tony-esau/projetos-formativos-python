"""Laço principal do terminal: prompt, leitura da linha e histórico."""

import getpass
import sys
from contextlib import nullcontext, redirect_stdout
from enum import Enum
from pathlib import Path

import minishell.comandos  # noqa: F401  (registra os comandos)
from minishell.comandos.sistema import executar_externo
from minishell.linha import (
    dividir,
    expandir_apelido,
    expandir_historico,
    separar_encadeamento,
    separar_redirecionamento,
)
from minishell.registro import ErroComando, SairDoShell, buscar_comando
from minishell.sessao import Sessao

NOME_TERMINAL = "mini"
NOME_HISTORICO = "historico.txt"
# Quantas linhas do histórico são carregadas ao abrir o terminal.
LIMITE_HISTORICO = 1000

# Reexportadas para quem importava daqui.
__all__ = ["Shell", "dividir", "expandir_historico", "main"]


class Resultado(Enum):
    """Como terminou a execução de um comando."""

    SUCESSO = "sucesso"
    FALHA = "falha"
    SAIR = "sair"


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
        except ErroComando as erro:
            mostrar_erro(str(erro))
            return True
        if expandida != linha:
            print(expandida)
        self.registrar_no_historico(expandida)
        try:
            resultado = self.executar_cadeia(expandida)
        except KeyboardInterrupt:
            print()
            mostrar_erro("Comando cancelado.")
            return True
        return resultado is not Resultado.SAIR

    def executar_cadeia(
        self, linha: str, usar_apelidos: bool = True
    ) -> Resultado:
        """Executa os comandos ligados por "&&", parando no primeiro erro.

        Cada parte pode ser um apelido. Um apelido é expandido uma vez só,
        para que um apelido que cita outro não entre em laço infinito.
        """
        try:
            segmentos = separar_encadeamento(linha)
        except ErroComando as erro:
            mostrar_erro(str(erro))
            return Resultado.FALHA
        resultado = Resultado.SUCESSO
        for segmento in segmentos:
            apelidos = self.sessao.ler_apelidos() if usar_apelidos else {}
            expandido = expandir_apelido(segmento, apelidos)
            if expandido != segmento:
                resultado = self.executar_cadeia(expandido, False)
            else:
                resultado = self.executar_segmento(segmento)
            if resultado is not Resultado.SUCESSO:
                break
        return resultado

    def executar_segmento(self, segmento: str) -> Resultado:
        """Executa um único comando, com ou sem redirecionamento (>).

        Todos os erros viram mensagem; o resultado diz se deu certo.
        """
        try:
            comando, arquivo, modo = separar_redirecionamento(segmento)
            partes = dividir(comando)
            if not partes:
                return Resultado.SUCESSO
            if arquivo is None:
                saida = nullcontext(None)
            else:
                saida = self.abrir_saida(arquivo, modo)
            with saida as destino:
                return self.rodar_comando(comando, partes, destino)
        except SairDoShell:
            return Resultado.SAIR
        except ErroComando as erro:
            mostrar_erro(str(erro))
        except FileNotFoundError as erro:
            mostrar_erro(f"Não encontrado: {erro.filename or erro}")
        except PermissionError as erro:
            mostrar_erro(f"Sem permissão para acessar: {erro.filename}")
        except OSError as erro:
            mostrar_erro(erro.strerror or str(erro))
        except Exception as erro:  # noqa: BLE001
            mostrar_erro(f"Erro inesperado: {erro}")
        return Resultado.FALHA

    def abrir_saida(self, texto: str, modo: str):
        """Abre o arquivo que vai receber a saída do comando."""
        caminho = self.sessao.caminho(texto)
        if not caminho.parent.is_dir():
            raise ErroComando(f"A pasta não existe: {caminho.parent}")
        if caminho.is_dir():
            raise ErroComando(f"É uma pasta, não um arquivo: {caminho}")
        return open(caminho, modo, encoding="utf-8")

    def rodar_comando(
        self, comando: str, partes: list[str], destino
    ) -> Resultado:
        """Roda um comando interno ou do sistema, escrevendo em destino.

        Se destino for None, a saída vai para a tela.
        """
        nome, args = partes[0], partes[1:]
        comando_ = buscar_comando(nome)
        if comando_ is None:
            codigo = executar_externo(self.sessao, comando, nome, destino)
            return Resultado.SUCESSO if codigo == 0 else Resultado.FALHA
        redirecionar = (
            redirect_stdout(destino) if destino is not None
            else nullcontext()
        )
        with redirecionar:
            comando_.funcao(self.sessao, args)
        return Resultado.SUCESSO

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
