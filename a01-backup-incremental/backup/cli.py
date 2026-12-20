"""Interface de linha de comando, com os subcomandos do backup."""

import argparse
import logging
import sys
from pathlib import Path

from backup.ignorar import criar_filtro, ler_padroes
from backup.manifesto import ler_manifesto, listar_versoes
from backup.operacoes import (
    ErroBackup,
    compactar_versao,
    executar_backup,
    restaurar,
    validar_pastas,
)

# Palavra aceita no lugar do nome da versão para restaurar a mais nova.
ULTIMA = "ultima"

NOME_LOG = "backup.log"
FORMATO_LOG = "%(asctime)s %(levelname)s %(message)s"
FORMATO_DATA_LOG = "%d/%m/%Y %H:%M:%S"

log = logging.getLogger("backup")


def formatar_tamanho(quantidade: int) -> str:
    """Formata bytes em B, KB, MB ou GB, com vírgula decimal."""
    valor = float(quantidade)
    for unidade in ["B", "KB", "MB", "GB"]:
        if valor < 1024 or unidade == "GB":
            break
        valor /= 1024
    if unidade == "B":
        return f"{quantidade} B"
    return f"{valor:.1f} {unidade}".replace(".", ",")


def plural(quantidade: int, singular: str, plural_: str) -> str:
    """Escreve a quantidade com a palavra no singular ou no plural."""
    palavra = singular if quantidade == 1 else plural_
    return f"{quantidade} {palavra}"


def criar_parser() -> argparse.ArgumentParser:
    """Monta o parser com os subcomandos executar, listar e restaurar."""
    parser = argparse.ArgumentParser(
        prog="python -m backup",
        description=(
            "Backup incremental de pastas: copia só o que mudou, guarda "
            "versões e restaura qualquer uma delas."
        ),
    )
    subparsers = parser.add_subparsers(
        dest="comando", required=True, metavar="COMANDO"
    )

    executar = subparsers.add_parser(
        "executar",
        help="faz um novo backup da origem no destino",
        description="Copia para o destino só o que mudou na origem.",
    )
    executar.add_argument("origem", type=Path, help="pasta a ser copiada")
    executar.add_argument(
        "destino", type=Path, help="pasta onde ficam as versões"
    )
    executar.add_argument(
        "--compactar",
        action="store_true",
        help="gera também um .zip com o estado completo da versão",
    )

    listar = subparsers.add_parser(
        "listar",
        help="mostra as versões guardadas no destino",
        description="Mostra as versões guardadas, da mais antiga à nova.",
    )
    listar.add_argument(
        "destino", type=Path, help="pasta onde ficam as versões"
    )

    restaurar_ = subparsers.add_parser(
        "restaurar",
        help="reconstrói uma versão em uma pasta de saída",
        description="Reconstrói o estado da origem em uma versão.",
    )
    restaurar_.add_argument(
        "destino", type=Path, help="pasta onde ficam as versões"
    )
    restaurar_.add_argument(
        "versao",
        help=f"nome da versão (AAAA-MM-DD_HHMMSS) ou '{ULTIMA}'",
    )
    restaurar_.add_argument(
        "saida", type=Path, help="pasta vazia onde a versão será montada"
    )
    return parser


def configurar_log(destino: Path) -> logging.Handler:
    """Passa a registrar o log em backup.log, dentro do destino.

    Devolve o handler, para que ele seja fechado no fim do comando.
    """
    destino.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(destino / NOME_LOG, encoding="utf-8")
    handler.setFormatter(
        logging.Formatter(FORMATO_LOG, datefmt=FORMATO_DATA_LOG)
    )
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    return handler


def avisar_falhas(falhas: dict[str, str]) -> None:
    """Mostra os arquivos que não puderam ser lidos, se houver."""
    if not falhas:
        return
    if len(falhas) == 1:
        aviso = "1 arquivo não pôde ser lido"
    else:
        aviso = f"{len(falhas)} arquivos não puderam ser lidos"
    print(f"Atenção: {aviso} (detalhes em {NOME_LOG}):", file=sys.stderr)
    for caminho in falhas:
        print(f"  {caminho}", file=sys.stderr)


def comando_executar(origem: Path, destino: Path, compactar: bool) -> None:
    """Roda o backup e mostra o resumo do que foi feito."""
    ignorar = criar_filtro(ler_padroes(origem))
    resultado = executar_backup(origem, destino, ignorar=ignorar)
    avisar_falhas(resultado.falhas)
    if resultado.versao is None:
        print("Nada mudou desde o último backup. Nenhuma versão criada.")
        if compactar:
            print("Nenhum .zip foi gerado, porque não há versão nova.")
        return
    copiados = len(resultado.copiados)
    tamanho = formatar_tamanho(resultado.bytes_copiados)
    print(f"Backup concluído: versão {resultado.versao}")
    print(f"  Copiados:    {plural(copiados, 'arquivo', 'arquivos')}"
          f" ({tamanho})")
    print(f"  Inalterados: {resultado.inalterados}")
    print(f"  Removidos:   {len(resultado.removidos)}")
    print(f"  Renomeados:  {len(resultado.renomeados)}")
    if compactar:
        caminho_zip = compactar_versao(destino, resultado.versao)
        print(f"  Compactado:  {caminho_zip}")


def texto_renomeados(manifesto: dict) -> str:
    """Texto com os renomeados da versão, vazio se não houver.

    Manifestos antigos, sem o campo "renomeados", também funcionam.
    """
    quantidade = len(manifesto.get("renomeados", []))
    if quantidade == 0:
        return ""
    return f", {plural(quantidade, 'renomeado', 'renomeados')}"


def comando_listar(destino: Path) -> None:
    """Mostra uma linha com o resumo de cada versão do destino."""
    versoes = listar_versoes(destino)
    if not versoes:
        print(f"Nenhuma versão encontrada em {destino}.")
        return
    print(f"Versões em {destino}:")
    for versao in versoes:
        manifesto = ler_manifesto(destino / versao)
        arquivos = manifesto["arquivos"]
        guardados = [
            dados for dados in arquivos.values()
            if dados["versao"] == versao
        ]
        tamanho = formatar_tamanho(
            sum(dados["tamanho"] for dados in guardados)
        )
        print(
            f"  {versao}  {manifesto['criado_em']}  "
            f"{plural(len(arquivos), 'arquivo', 'arquivos')}, "
            f"{plural(len(guardados), 'copiado', 'copiados')} "
            f"({tamanho}), "
            f"{plural(len(manifesto['removidos']), 'removido', 'removidos')}"
            f"{texto_renomeados(manifesto)}"
        )


def comando_restaurar(destino: Path, versao: str, saida: Path) -> None:
    """Restaura a versão pedida e mostra quantos arquivos voltaram."""
    if versao == ULTIMA:
        versoes = listar_versoes(destino)
        if not versoes:
            raise ErroBackup(f"Nenhuma versão encontrada em {destino}.")
        versao = versoes[-1]
    quantidade = restaurar(destino, versao, saida)
    print(
        f"Versão {versao} restaurada em {saida}: "
        f"{plural(quantidade, 'arquivo', 'arquivos')}."
    )


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada da linha de comando. Devolve o código de saída.

    Erros esperados viram uma mensagem curta, sem traceback.
    """
    args = criar_parser().parse_args(argv)
    handler = None
    try:
        if args.comando == "executar":
            validar_pastas(args.origem, args.destino)
            handler = configurar_log(args.destino)
            comando_executar(args.origem, args.destino, args.compactar)
        elif args.comando == "listar":
            comando_listar(args.destino)
        elif args.comando == "restaurar":
            if args.destino.is_dir():
                handler = configurar_log(args.destino)
            comando_restaurar(args.destino, args.versao, args.saida)
    except ErroBackup as erro:
        log.error("%s", erro)
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    except OSError as erro:
        log.error("Erro ao acessar arquivos: %s", erro)
        print(f"Erro ao acessar arquivos: {erro}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        log.error("Operação interrompida pelo usuário.")
        print("\nOperação interrompida pelo usuário.", file=sys.stderr)
        return 130
    finally:
        if handler is not None:
            log.removeHandler(handler)
            handler.close()
    return 0
