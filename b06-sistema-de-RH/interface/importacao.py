"""As telas da importação de funcionários por planilha."""

from pathlib import Path
from urllib.parse import unquote, urlparse

from rh.formatacao import formatar_moeda
from rh.importacao import planilha
from rh.organizacao.empresa import Empresa
from rh.pessoas.analista_rh import AnalistaRH

from interface import entrada, tela
from interface.documentos import (PASTA_DOCUMENTOS, arquivo_pronto,
                                  avisar_biblioteca)


def caminho_digitado(texto: str) -> Path:
    """Limpa o caminho que a pessoa colou ou arrastou para o terminal.

    Ao arrastar um arquivo, o terminal costuma colar o caminho entre
    aspas, e o VS Code cola um endereço 'file:///...'. Os dois viram
    um caminho normal, e '~' vira a pasta do usuário.
    """

    texto = texto.strip().strip("'\"")
    if texto.startswith("file://"):
        texto = unquote(urlparse(texto).path)
    return Path(texto).expanduser()


def baixar_modelo(empresa: Empresa, pasta: Path = PASTA_DOCUMENTOS):
    """Gera a planilha modelo, com os cargos e setores da empresa.

    Sem o openpyxl, o modelo sai em CSV, que serve do mesmo jeito.
    """

    pasta.mkdir(parents=True, exist_ok=True)
    try:
        caminho = planilha.salvar_modelo_xlsx(
            empresa, pasta / "modelo-de-importacao.xlsx")
    except ModuleNotFoundError:
        caminho = planilha.salvar_modelo_csv(
            empresa, pasta / "modelo-de-importacao.csv")
    arquivo_pronto(caminho, "Modelo salvo")


def importar_planilha(empresa: Empresa, analista: AnalistaRH):
    """Lê a planilha, mostra o que entra e o que não entra, e admite."""

    tela.info("Aceita .xlsx ou .csv com as colunas do modelo. Dica: "
              "arraste o arquivo para o terminal para colar o caminho.")
    texto = entrada.ler_texto("\nCaminho da planilha (Enter cancela)",
                              obrigatorio=False)
    if texto is None:
        return
    caminho = caminho_digitado(texto)
    try:
        linhas = planilha.ler(caminho)
    except ModuleNotFoundError as erro:
        avisar_biblioteca(erro)
        return
    validas, erros = planilha.conferir(linhas, empresa, entrada.hoje())

    if validas:
        tela.secao(f"Prontas para entrar ({len(validas)})")
        tela.tabela([("Linha", 5), ("Nome", 24), ("Cargo", 20),
                     ("Setor", 12), ("Salário", 12), ("Admissão", 10)],
                    [[str(v.numero), v.nome, v.cargo.nome, v.setor.nome,
                      formatar_moeda(v.salario), f"{v.admissao:%d/%m/%Y}"]
                     for v in validas])
    if erros:
        tela.secao(f"Com problema ({len(erros)})")
        for erro in erros:
            tela.aviso(str(erro))
    if not validas:
        tela.texto()
        tela.erro("Nenhuma linha pode entrar. Corrija a planilha e tente "
                  "de novo.")
        return
    if erros:
        tela.texto()
        tela.info("As linhas com problema ficam de fora. Depois de "
                  "corrigir, importe de novo só elas.")
    if not entrada.confirmar(f"\nAdmitir {len(validas)} pessoa(s)?"):
        return
    admitidos, falhas = planilha.importar(analista, validas)
    if admitidos:
        tela.sucesso(f"{len(admitidos)} pessoa(s) admitida(s), matrículas "
                     f"{admitidos[0].matricula} a "
                     f"{admitidos[-1].matricula}.")
    for falha in falhas:
        tela.erro(str(falha))
