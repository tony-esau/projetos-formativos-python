"""Lixeira do terminal: o que é apagado pode ser recuperado depois.

Cada item apagado é movido para a pasta "itens" da lixeira, com um
número como nome. O arquivo indice.json guarda, para cada número, o
nome original, a pasta de onde o item saiu e quando foi apagado.
"""

import json
import shutil
from datetime import datetime
from pathlib import Path

from minishell.registro import ErroComando

NOME_INDICE = "indice.json"


class Lixeira:
    """Guarda itens apagados e permite recuperá-los ou apagá-los de vez."""

    def __init__(self, pasta: Path) -> None:
        """Usa a pasta indicada para guardar os itens e o índice."""
        self.pasta = pasta
        self.pasta_itens = pasta / "itens"
        self.arquivo_indice = pasta / NOME_INDICE

    def listar(self) -> list[dict]:
        """Devolve os itens da lixeira, do mais antigo ao mais novo."""
        if not self.arquivo_indice.is_file():
            return []
        with open(self.arquivo_indice, encoding="utf-8") as arquivo:
            return json.load(arquivo)

    def gravar(self, itens: list[dict]) -> None:
        """Grava o índice da lixeira."""
        self.pasta.mkdir(parents=True, exist_ok=True)
        with open(self.arquivo_indice, "w", encoding="utf-8") as arquivo:
            json.dump(itens, arquivo, ensure_ascii=False, indent=2)

    def mover_para_lixeira(self, caminho: Path) -> dict:
        """Move o arquivo ou a pasta para a lixeira e registra no índice."""
        itens = self.listar()
        numero = max((item["numero"] for item in itens), default=0) + 1
        e_pasta = caminho.is_dir()
        self.pasta_itens.mkdir(parents=True, exist_ok=True)
        shutil.move(str(caminho), str(self.pasta_itens / str(numero)))
        item = {
            "numero": numero,
            "nome": caminho.name,
            "origem": str(caminho.parent),
            "pasta": e_pasta,
            "apagado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
        }
        itens.append(item)
        self.gravar(itens)
        return item

    def encontrar(self, texto: str) -> dict:
        """Acha um item pelo número ou pelo nome (o mais recente)."""
        itens = self.listar()
        if texto.isdigit():
            encontrados = [i for i in itens if i["numero"] == int(texto)]
        else:
            encontrados = [i for i in itens if i["nome"] == texto]
        if not encontrados:
            raise ErroComando(f'"{texto}" não está na lixeira.')
        return encontrados[-1]

    def recuperar(self, texto: str) -> Path:
        """Devolve o item para a pasta de onde ele saiu."""
        item = self.encontrar(texto)
        destino = Path(item["origem"]) / item["nome"]
        if destino.exists():
            raise ErroComando(
                f"Já existe algo com esse nome no lugar original: {destino}"
            )
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self.pasta_itens / str(item["numero"])), destino)
        itens = [i for i in self.listar() if i["numero"] != item["numero"]]
        self.gravar(itens)
        return destino

    def esvaziar(self) -> int:
        """Apaga de vez tudo o que está na lixeira. Devolve a quantidade."""
        quantidade = len(self.listar())
        if self.pasta_itens.exists():
            shutil.rmtree(self.pasta_itens)
        self.gravar([])
        return quantidade
