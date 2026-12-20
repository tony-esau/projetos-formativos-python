"""Comandos de arquivos: listar, ler, criar, copiar, mover, apagar e
a lixeira, além de info, hash e procurar."""

import hashlib
import os
import shutil
from pathlib import Path

from minishell.formatacao import formatar_data, formatar_tamanho
from minishell.lixeira import Lixeira
from minishell.registro import ErroComando, comando
from minishell.sessao import Sessao

TAMANHO_BLOCO = 64 * 1024
# Pastas puladas pelo procurar, porque costumam ter muitos arquivos que
# não interessam (ambientes virtuais, caches, repositórios do Git).
PASTAS_PULADAS = {".git", ".venv", "venv", "__pycache__", "node_modules"}
ALGORITMOS_HASH = ("md5", "sha1", "sha256")


def lixeira_da(sessao: Sessao) -> Lixeira:
    """Devolve a lixeira que fica na pasta de dados do terminal."""
    return Lixeira(sessao.pasta_dados / "lixeira")


def separar_opcoes(
    args: list[str], permitidas: set[str]
) -> tuple[set[str], list[str]]:
    """Separa opções como "-d" e "-r" dos demais argumentos."""
    opcoes = set()
    restantes = []
    for arg in args:
        if arg.startswith("-") and len(arg) > 1 and not arg[1].isdigit():
            if arg not in permitidas:
                lista = ", ".join(sorted(permitidas)) or "nenhuma"
                raise ErroComando(
                    f'Opção desconhecida: {arg} (opções aceitas: {lista})'
                )
            opcoes.add(arg)
        else:
            restantes.append(arg)
    return opcoes, restantes


def exigir_existente(sessao: Sessao, texto: str) -> Path:
    """Transforma o texto em caminho e confere se ele existe."""
    caminho = sessao.caminho(texto)
    if not caminho.exists():
        raise ErroComando(f"Não existe: {caminho}")
    return caminho


def exigir_arquivo(sessao: Sessao, texto: str) -> Path:
    """Transforma o texto em caminho e confere se é um arquivo."""
    caminho = exigir_existente(sessao, texto)
    if caminho.is_dir():
        raise ErroComando(f"É uma pasta, não um arquivo: {caminho}")
    return caminho


# --------------------------------------------------------------- listar

def ordenar_itens(pasta: Path) -> list[Path]:
    """Lista a pasta com as subpastas primeiro, em ordem alfabética."""
    return sorted(
        pasta.iterdir(),
        key=lambda item: (not item.is_dir(), item.name.lower()),
    )


def mostrar_em_colunas(nomes: list[str]) -> None:
    """Mostra os nomes em colunas, do tamanho da janela do terminal."""
    largura_tela = shutil.get_terminal_size((80, 24)).columns
    largura = max(len(nome) for nome in nomes) + 2
    colunas = max(1, largura_tela // largura)
    linhas = -(-len(nomes) // colunas)  # divisão arredondada para cima
    for linha in range(linhas):
        partes = nomes[linha::linhas]
        print("".join(nome.ljust(largura) for nome in partes).rstrip())


def tamanho_da_pasta(pasta: Path) -> int:
    """Soma o tamanho de todos os arquivos dentro da pasta."""
    total = 0
    for raiz, _, arquivos in os.walk(pasta):
        for nome in arquivos:
            try:
                total += Path(raiz, nome).stat().st_size
            except OSError:
                continue
    return total


@comando("listar")
def listar(sessao: Sessao, args: list[str]) -> None:
    """Lista o conteúdo de uma pasta.

    Uso:
      listar            lista a pasta atual
      listar PASTA      lista outra pasta
      listar -d         mostra detalhes: tamanho e data de modificação

    As pastas aparecem primeiro e terminam com "/".
    """
    opcoes, restantes = separar_opcoes(args, {"-d"})
    pasta = (
        exigir_existente(sessao, restantes[0])
        if restantes else sessao.pasta_atual
    )
    if not pasta.is_dir():
        raise ErroComando(f"Não é uma pasta: {pasta}")
    itens = ordenar_itens(pasta)
    if not itens:
        print("(pasta vazia)")
        return
    if "-d" not in opcoes:
        mostrar_em_colunas(
            [item.name + ("/" if item.is_dir() else "") for item in itens]
        )
        return
    for item in itens:
        info = item.stat()
        if item.is_dir():
            tipo, tamanho = "pasta  ", "-"
        else:
            tipo, tamanho = "arquivo", formatar_tamanho(info.st_size)
        nome = item.name + ("/" if item.is_dir() else "")
        data = formatar_data(info.st_mtime)
        print(f"  {tipo}  {tamanho:>10}  {data}  {nome}")
    print(f"\n{len(itens)} {'item' if len(itens) == 1 else 'itens'}")


# ----------------------------------------------------------------- ler

def parece_binario(caminho: Path) -> bool:
    """Diz se o arquivo parece binário (tem bytes nulos no começo)."""
    with open(caminho, "rb") as arquivo:
        return b"\0" in arquivo.read(1024)


def ler_texto(caminho: Path) -> str:
    """Lê um arquivo de texto em UTF-8 ou, se falhar, em Latin-1.

    Muitos arquivos antigos do Windows usam Latin-1 (ou cp1252), e
    abri-los como UTF-8 daria erro nos acentos.
    """
    try:
        return caminho.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return caminho.read_text(encoding="latin-1")


@comando("ler")
def ler(sessao: Sessao, args: list[str]) -> None:
    """Mostra o conteúdo de um ou mais arquivos de texto.

    Uso:
      ler ARQUIVO
      ler "nome com espaço.txt"
      ler ARQUIVO1 ARQUIVO2
    """
    if not args:
        raise ErroComando("Diga qual arquivo ler: ler ARQUIVO")
    for texto in args:
        caminho = exigir_arquivo(sessao, texto)
        if parece_binario(caminho):
            raise ErroComando(
                f"{caminho.name} parece ser um arquivo binário, não texto."
            )
        if len(args) > 1:
            print(f"==> {caminho.name} <==")
        print(ler_texto(caminho), end="")
        if len(args) > 1:
            print()


# ------------------------------------------------------ criar e pastas

@comando("criar")
def criar(sessao: Sessao, args: list[str]) -> None:
    """Cria arquivos vazios. Se já existirem, só atualiza a data.

    Uso:
      criar ARQUIVO [ARQUIVO2 ...]
    """
    if not args:
        raise ErroComando("Diga o nome do arquivo: criar ARQUIVO")
    for texto in args:
        caminho = sessao.caminho(texto)
        if not caminho.parent.is_dir():
            raise ErroComando(f"A pasta não existe: {caminho.parent}")
        if caminho.is_dir():
            raise ErroComando(f"Já existe uma pasta com esse nome: {texto}")
        caminho.touch()


@comando("criarpasta")
def criarpasta(sessao: Sessao, args: list[str]) -> None:
    """Cria pastas, inclusive as intermediárias que faltarem.

    Uso:
      criarpasta PASTA [PASTA2 ...]
      criarpasta projetos/novo/dados
    """
    if not args:
        raise ErroComando("Diga o nome da pasta: criarpasta PASTA")
    for texto in args:
        caminho = sessao.caminho(texto)
        if caminho.exists():
            raise ErroComando(f"Já existe: {caminho}")
        caminho.mkdir(parents=True)


# ------------------------------------------------------ copiar e mover

def preparar_destino(
    sessao: Sessao, origem: Path, texto_destino: str
) -> Path | None:
    """Decide o caminho final da cópia ou da mudança.

    Se o destino for uma pasta existente, o item vai para dentro dela.
    Se já existir um arquivo com o nome final, pergunta antes de
    substituir. Devolve None se o usuário não quiser substituir.
    """
    destino = sessao.caminho(texto_destino)
    if destino.is_dir():
        destino = destino / origem.name
    if destino == origem:
        raise ErroComando("A origem e o destino são o mesmo lugar.")
    if origem.is_dir() and destino.is_relative_to(origem):
        raise ErroComando("Não dá para colocar uma pasta dentro dela mesma.")
    if not destino.parent.is_dir():
        raise ErroComando(f"A pasta de destino não existe: {destino.parent}")
    if destino.exists():
        if destino.is_dir():
            raise ErroComando(f"Já existe uma pasta em {destino}")
        if not sessao.confirmar(f'Substituir "{destino.name}"?'):
            print("Nada foi feito.")
            return None
    return destino


@comando("copiar")
def copiar(sessao: Sessao, args: list[str]) -> None:
    """Copia um arquivo ou uma pasta inteira.

    Uso:
      copiar ORIGEM DESTINO
      copiar notas.txt backup/          copia para dentro da pasta
      copiar notas.txt notas-copia.txt  copia com outro nome

    Se o arquivo de destino já existir, pede confirmação.
    """
    if len(args) != 2:
        raise ErroComando("Use: copiar ORIGEM DESTINO")
    origem = exigir_existente(sessao, args[0])
    destino = preparar_destino(sessao, origem, args[1])
    if destino is None:
        return
    if origem.is_dir():
        shutil.copytree(origem, destino)
    else:
        shutil.copy2(origem, destino)


@comando("mover")
def mover(sessao: Sessao, args: list[str]) -> None:
    """Move ou renomeia um arquivo ou uma pasta.

    Uso:
      mover ORIGEM DESTINO
      mover notas.txt arquivo/          move para dentro da pasta
      mover notas.txt anotacoes.txt     renomeia

    Se o arquivo de destino já existir, pede confirmação.
    """
    if len(args) != 2:
        raise ErroComando("Use: mover ORIGEM DESTINO")
    origem = exigir_existente(sessao, args[0])
    if sessao.pasta_atual.is_relative_to(origem):
        raise ErroComando("Não dá para mover a pasta em que você está.")
    destino = preparar_destino(sessao, origem, args[1])
    if destino is None:
        return
    shutil.move(str(origem), str(destino))


# ------------------------------------------------------ apagar e lixeira

@comando("apagar")
def apagar(sessao: Sessao, args: list[str]) -> None:
    """Move arquivos ou pastas para a lixeira, pedindo confirmação.

    Uso:
      apagar ARQUIVO [ARQUIVO2 ...]
      apagar -r PASTA         pastas precisam do -r (recursivo)

    Nada é apagado de vez: use "lixeira" para ver os itens, "recuperar"
    para trazer de volta e "esvaziar" para apagar definitivamente.
    """
    opcoes, restantes = separar_opcoes(args, {"-r"})
    if not restantes:
        raise ErroComando("Diga o que apagar: apagar ARQUIVO")
    caminhos = [exigir_existente(sessao, texto) for texto in restantes]
    for caminho in caminhos:
        if caminho.is_dir() and "-r" not in opcoes:
            raise ErroComando(
                f'"{caminho.name}" é uma pasta. Use: apagar -r '
                f'"{caminho.name}"'
            )
        if sessao.pasta_atual.is_relative_to(caminho):
            raise ErroComando(
                "Não dá para apagar a pasta em que você está."
            )
        if caminho.is_relative_to(sessao.pasta_dados):
            raise ErroComando("Não dá para apagar os dados do terminal.")
    cesto = lixeira_da(sessao)
    for caminho in caminhos:
        tipo = "a pasta" if caminho.is_dir() else "o arquivo"
        if not sessao.confirmar(f'Mover {tipo} "{caminho.name}" para a '
                                "lixeira?"):
            print(f'"{caminho.name}" não foi apagado.')
            continue
        item = cesto.mover_para_lixeira(caminho)
        print(f'"{item["nome"]}" foi para a lixeira '
              f'(item {item["numero"]}).')


@comando("lixeira")
def lixeira(sessao: Sessao, args: list[str]) -> None:
    """Mostra o que está na lixeira.

    Uso:
      lixeira

    Para trazer um item de volta, use "recuperar NUMERO" ou
    "recuperar NOME".
    """
    itens = lixeira_da(sessao).listar()
    if not itens:
        print("A lixeira está vazia.")
        return
    for item in itens:
        nome = item["nome"] + ("/" if item["pasta"] else "")
        origem = sessao.formatar(Path(item["origem"]))
        print(f"  {item['numero']:>3}  {item['apagado_em']}  {nome}"
              f"  (de {origem})")


@comando("recuperar")
def recuperar(sessao: Sessao, args: list[str]) -> None:
    """Traz um item da lixeira de volta para onde ele estava.

    Uso:
      recuperar NUMERO     pelo número mostrado no comando "lixeira"
      recuperar NOME       pelo nome (o apagado mais recentemente)
    """
    if not args:
        raise ErroComando("Diga o que recuperar: recuperar NUMERO")
    destino = lixeira_da(sessao).recuperar(args[0])
    print(f"Recuperado em {sessao.formatar(destino)}")


@comando("esvaziar")
def esvaziar(sessao: Sessao, args: list[str]) -> None:
    """Apaga de vez tudo o que está na lixeira, pedindo confirmação."""
    quantidade = len(lixeira_da(sessao).listar())
    if quantidade == 0:
        print("A lixeira já está vazia.")
        return
    if not sessao.confirmar(
        f"Apagar de vez {quantidade} itens? Isso não tem volta."
    ):
        print("Nada foi apagado.")
        return
    lixeira_da(sessao).esvaziar()
    print("Lixeira esvaziada.")


# --------------------------------------------------- info, hash, procurar

@comando("info")
def info(sessao: Sessao, args: list[str]) -> None:
    """Mostra detalhes de um arquivo ou pasta.

    Uso:
      info ARQUIVO

    Mostra o caminho completo, o tipo, o tamanho e as datas de criação e
    de modificação.
    """
    if not args:
        raise ErroComando("Diga de qual item: info ARQUIVO")
    caminho = exigir_existente(sessao, args[0])
    dados = caminho.stat()
    if caminho.is_dir():
        tamanho = tamanho_da_pasta(caminho)
        quantidade = sum(1 for _ in caminho.iterdir())
        tipo = f"pasta ({quantidade} itens dentro)"
    else:
        extensao = caminho.suffix.lower() or "sem extensão"
        tipo = f"arquivo ({extensao})"
        tamanho = dados.st_size
    # No Windows, st_ctime é a data de criação; em outros sistemas, a
    # data de criação fica em st_birthtime, quando existe.
    criacao = getattr(dados, "st_birthtime", dados.st_ctime)
    print(f"  Nome:        {caminho.name}")
    print(f"  Caminho:     {caminho}")
    print(f"  Tipo:        {tipo}")
    print(f"  Tamanho:     {formatar_tamanho(tamanho)} ({tamanho} bytes)")
    print(f"  Criado em:   {formatar_data(criacao, segundos=True)}")
    print(f"  Modificado:  {formatar_data(dados.st_mtime, segundos=True)}")


def calcular_hash(caminho: Path, algoritmo: str) -> str:
    """Calcula o hash do arquivo lendo em blocos, como no A01."""
    calculadora = hashlib.new(algoritmo)
    with open(caminho, "rb") as arquivo:
        while bloco := arquivo.read(TAMANHO_BLOCO):
            calculadora.update(bloco)
    return calculadora.hexdigest()


@comando("hash")
def hash_(sessao: Sessao, args: list[str]) -> None:
    """Calcula o hash de um arquivo, para conferir se ele está íntegro.

    Uso:
      hash ARQUIVO               SHA-256
      hash ARQUIVO md5           também aceita md5 e sha1
    """
    if not args:
        raise ErroComando("Diga o arquivo: hash ARQUIVO")
    algoritmo = args[1].lower() if len(args) > 1 else "sha256"
    if algoritmo not in ALGORITMOS_HASH:
        raise ErroComando(
            f"Algoritmo desconhecido. Use: {', '.join(ALGORITMOS_HASH)}"
        )
    caminho = exigir_arquivo(sessao, args[0])
    print(f"{calcular_hash(caminho, algoritmo)}  {caminho.name}")


@comando("procurar")
def procurar(sessao: Sessao, args: list[str]) -> None:
    """Procura um texto dentro dos arquivos, nas subpastas também.

    Uso:
      procurar TEXTO            procura a partir da pasta atual
      procurar TEXTO PASTA      procura a partir de outra pasta
      procurar "duas palavras"

    Mostra o arquivo, o número da linha e a linha encontrada. Maiúsculas
    e minúsculas são tratadas como iguais. Arquivos binários e pastas
    como .git, .venv e __pycache__ são pulados, assim como a pasta de
    dados do terminal.
    """
    if not args:
        raise ErroComando('Diga o que procurar: procurar "texto"')
    texto = args[0].lower()
    pasta = (
        exigir_existente(sessao, args[1]) if len(args) > 1
        else sessao.pasta_atual
    )
    if pasta.is_file():
        arquivos = [pasta]
        pasta = pasta.parent
    else:
        arquivos = listar_arquivos_de_texto(pasta, sessao.pasta_dados)
    encontrados = 0
    for arquivo in arquivos:
        try:
            linhas = ler_texto(arquivo).splitlines()
        except OSError:
            continue
        for numero, linha in enumerate(linhas, start=1):
            if texto in linha.lower():
                relativo = arquivo.relative_to(pasta).as_posix()
                print(f"  {relativo}:{numero}: {linha.strip()[:100]}")
                encontrados += 1
    if encontrados == 0:
        print("Nada encontrado.")
    else:
        if encontrados == 1:
            print("1 linha encontrada.")
        else:
            print(f"{encontrados} linhas encontradas.")


def listar_arquivos_de_texto(pasta: Path, pular: Path) -> list[Path]:
    """Lista os arquivos de texto da pasta e das subpastas.

    Pula as pastas de PASTAS_PULADAS e a pasta indicada em pular (a dos
    dados do terminal, para o histórico não aparecer nos resultados).
    """
    arquivos = []
    for raiz, pastas, nomes in os.walk(pasta):
        pastas[:] = sorted(
            nome for nome in pastas
            if nome not in PASTAS_PULADAS and Path(raiz, nome) != pular
        )
        for nome in sorted(nomes):
            caminho = Path(raiz, nome)
            try:
                if not parece_binario(caminho):
                    arquivos.append(caminho)
            except OSError:
                continue
    return arquivos
