"""As telas dos relatórios: escolher, mostrar e exportar para Excel ou
CSV, e o painel completo no Excel."""

from collections.abc import Callable
from datetime import date
from pathlib import Path

from rh.organizacao.empresa import Empresa
from rh.relatorios.relatorio import Relatorio
from rh.relatorios.relatorios_rh import RelatoriosRH

from interface import entrada, tela
from interface.documentos import exportar_relatorio, painel_no_excel
from interface.menu import Opcao, Secao, rodar_menu
from interface.menu_folha import escolher_folha

PASTA_RELATORIOS = Path(__file__).resolve().parent.parent / "dados" / \
    "relatorios"

# Nenhuma coluna fica mais larga que isso, para caber no terminal.
LARGURA_MAXIMA = 40


def larguras(relatorio: Relatorio) -> list[tuple[str, int]]:
    """Cada coluna fica do tamanho do maior texto dela (título incluso).
    """

    textos = relatorio.textos()
    return [(titulo, min(LARGURA_MAXIMA,
                         max([len(titulo),
                              *(len(linha[i]) for linha in textos)])))
            for i, titulo in enumerate(relatorio.titulos())]


def mostrar_relatorio(relatorio: Relatorio):
    """Mostra a tabela e a observação, se houver."""

    tela.secao(relatorio.titulo)
    tela.tabela(larguras(relatorio), relatorio.textos())
    if relatorio.observacao:
        tela.texto()
        tela.info(relatorio.observacao)


def mostrar_e_exportar(relatorio: Relatorio, pasta: Path):
    """Mostra o relatório e oferece gravar no Excel ou em CSV."""

    mostrar_relatorio(relatorio)
    if relatorio.linhas:
        exportar_relatorio(relatorio, pasta)


def ler_periodo() -> tuple[date, date]:
    """Lê o início e o fim de um período."""

    return entrada.ler_data("Início"), entrada.ler_data("Fim")


def ler_ano() -> int:
    """Lê um ano. Enter vazio devolve o ano atual."""

    texto = entrada.ler_texto("Ano (Enter = este ano)", obrigatorio=False)
    while texto is not None and not (texto.isdigit() and len(texto) == 4):
        tela.erro("Digite o ano com 4 algarismos, como 2026.")
        texto = entrada.ler_texto("Ano (Enter = este ano)",
                                  obrigatorio=False)
    return int(texto) if texto else entrada.hoje().year


def custo_por_setor(relatorios: RelatoriosRH, empresa: Empresa,
                    pasta: Path):
    """Escolhe uma folha e mostra os totais por setor."""

    folha = escolher_folha(empresa)
    if folha is not None:
        mostrar_e_exportar(relatorios.custo_por_setor(folha.competencia,
                                                      folha.tipo), pasta)


def menu_relatorios(empresa: Empresa, pasta: Path = PASTA_RELATORIOS):
    """O submenu de relatórios do RH."""

    relatorios = RelatoriosRH(empresa)

    def ver(montar: Callable[[], Relatorio]) -> Callable[[], None]:
        """Cria a ação que monta o relatório e mostra.

        Esta função devolve outra função (uma closure): a ação lembra
        de 'montar' mesmo depois que 'ver' terminou. Assim, o
        relatório só é calculado quando a opção é escolhida.
        """

        return lambda: mostrar_e_exportar(montar(), pasta)

    rodar_menu("Relatórios", [
        Secao("Pessoas"),
        Opcao("Quadro de pessoal", ver(relatorios.quadro_de_pessoal)),
        Opcao("Salários por cargo", ver(relatorios.salarios_por_cargo)),
        Opcao("Rotatividade de um período",
              ver(lambda: relatorios.rotatividade(*ler_periodo()))),
        Opcao("Faltas por setor",
              ver(lambda: relatorios.faltas_por_setor(*ler_periodo()))),
        Opcao("Férias vencidas ou a vencer",
              ver(lambda: relatorios.ferias_a_vencer(
                  entrada.hoje(),
                  entrada.ler_inteiro("Vencendo em até quantos dias",
                                      1, 365)))),
        Secao("Folha e benefícios"),
        Opcao("Folha de um mês por setor",
              lambda: custo_por_setor(relatorios, empresa, pasta)),
        Opcao("Evolução da folha", ver(relatorios.evolucao_da_folha)),
        Opcao("Custo dos benefícios", ver(relatorios.custo_dos_beneficios)),
        Secao("Desempenho"),
        Opcao("Desempenho por setor",
              ver(lambda: relatorios.desempenho_por_setor(ler_ano()))),
        Opcao("Distribuição das notas",
              ver(lambda: relatorios.distribuicao_das_notas(ler_ano()))),
        Secao("Recrutamento"),
        Opcao("Funil de recrutamento",
              ver(relatorios.funil_de_recrutamento)),
        Secao("Exportar"),
        Opcao("Painel completo no Excel, com gráficos",
              lambda: painel_no_excel(empresa, pasta)),
    ])
