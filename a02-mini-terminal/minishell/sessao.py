"""Estado do terminal: pasta atual, pasta anterior, histórico e dados.

A sessão guarda a pasta atual em vez de usar os.chdir. Assim, cada
sessão é independente, o que facilita os testes, e os comandos do
sistema recebem a pasta atual pelo parâmetro cwd do subprocess.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from minishell.registro import ErroComando

NOME_FAVORITOS = "favoritos.json"
NOME_APELIDOS = "apelidos.json"


@dataclass
class Sessao:
    """Tudo o que os comandos precisam saber sobre o terminal."""

    pasta_atual: Path
    # Pasta usada no "~" e mostrada como "~" no prompt.
    inicio: Path = field(default_factory=Path.home)
    # Pasta onde ficam o histórico, os favoritos e os demais dados.
    pasta_dados: Path = field(
        default_factory=lambda: Path.home() / ".mini"
    )
    pasta_anterior: Path | None = None
    historico: list[str] = field(default_factory=list)
    # Função usada para perguntar algo ao usuário (trocada nos testes).
    perguntar: Callable[[str], str] = input

    def caminho(self, texto: str) -> Path:
        """Transforma o texto digitado em um caminho absoluto.

        Aceita "~" (pasta inicial), "@favorito" (pasta marcada), caminhos
        absolutos e caminhos relativos à pasta atual. Também aceita o
        resto do caminho depois de "~" e de "@favorito", como em
        "~/projetos" ou "@projetos/a01".
        """
        if texto == "~" or texto.startswith(("~/", "~\\")):
            return (self.inicio / texto[2:]).resolve()
        if texto.startswith("@"):
            nome, _, resto = texto[1:].replace("\\", "/").partition("/")
            return (self.favorito(nome) / resto).resolve()
        digitado = Path(texto)
        if digitado.is_absolute():
            return digitado.resolve()
        return (self.pasta_atual / digitado).resolve()

    def mudar_para(self, pasta: Path) -> None:
        """Muda a pasta atual, guardando a anterior para o "voltar"."""
        self.pasta_anterior = self.pasta_atual
        self.pasta_atual = pasta

    def formatar(self, caminho: Path) -> str:
        """Mostra o caminho com "~" quando ele está dentro do início."""
        try:
            relativo = caminho.relative_to(self.inicio)
        except ValueError:
            return str(caminho)
        if relativo == Path("."):
            return "~"
        return f"~/{relativo.as_posix()}"

    def confirmar(self, pergunta: str) -> bool:
        """Pergunta sim ou não. Só "s" ou "sim" contam como sim.

        Enter, qualquer outra resposta, Ctrl+C ou fim da entrada contam
        como não, para que nada seja apagado por engano.
        """
        try:
            resposta = self.perguntar(f"{pergunta} [s/N] ")
        except (KeyboardInterrupt, EOFError):
            print()
            return False
        return resposta.strip().lower() in {"s", "sim"}

    def ler_json(self, nome_arquivo: str) -> dict:
        """Lê um arquivo JSON da pasta de dados ({} se não existir)."""
        arquivo = self.pasta_dados / nome_arquivo
        if not arquivo.is_file():
            return {}
        with open(arquivo, encoding="utf-8") as entrada:
            return json.load(entrada)

    def gravar_json(self, nome_arquivo: str, dados: dict) -> None:
        """Grava um dicionário em JSON na pasta de dados."""
        self.pasta_dados.mkdir(parents=True, exist_ok=True)
        arquivo = self.pasta_dados / nome_arquivo
        with open(arquivo, "w", encoding="utf-8") as saida:
            json.dump(dados, saida, ensure_ascii=False, indent=2)

    def ler_favoritos(self) -> dict[str, str]:
        """Lê os favoritos salvos, no formato {nome: caminho}."""
        return self.ler_json(NOME_FAVORITOS)

    def gravar_favoritos(self, favoritos: dict[str, str]) -> None:
        """Grava os favoritos."""
        self.gravar_json(NOME_FAVORITOS, favoritos)

    def ler_apelidos(self) -> dict[str, str]:
        """Lê os apelidos salvos, no formato {nome: comando}."""
        return self.ler_json(NOME_APELIDOS)

    def gravar_apelidos(self, apelidos: dict[str, str]) -> None:
        """Grava os apelidos."""
        self.gravar_json(NOME_APELIDOS, apelidos)

    def favorito(self, nome: str) -> Path:
        """Devolve a pasta de um favorito, ou gera erro se não existir."""
        favoritos = self.ler_favoritos()
        if nome not in favoritos:
            raise ErroComando(
                f'O favorito "@{nome}" não existe. '
                'Digite "marcar" para ver os favoritos.'
            )
        return Path(favoritos[nome])
