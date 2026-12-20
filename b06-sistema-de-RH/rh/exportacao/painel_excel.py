"""O painel de RH: uma planilha só, com os números da empresa inteira.

A primeira aba é um resumo com os indicadores e três gráficos. As
outras trazem o cadastro, todos os holerites (bons para tabela
dinâmica) e cada relatório com o seu gráfico.
"""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from rh.exportacao.arquivos import com_data, preparar
from rh.exportacao.excel import (AZUL, CINZA, CINZA_CLARO, FINA, FORMATOS,
                                 criar_grafico, escrever_relatorio,
                                 nome_da_aba, valor_para_excel)
from rh.folha.tipo_folha import TipoFolha
from rh.organizacao.empresa import Empresa
from rh.recrutamento.vaga import StatusVaga
from rh.relatorios.relatorio import Coluna, Relatorio, TipoColuna
from rh.relatorios.relatorios_rh import RelatoriosRH

T = TipoColuna


def nome_de_arquivo(hoje: date) -> str:
    """'painel-de-rh-17-12-2026.xlsx'."""

    return com_data("Painel de RH", hoje, "xlsx")


def cadastro(empresa: Empresa, hoje: date) -> Relatorio:
    """Todos os funcionários, ativos e desligados, um por linha."""

    colunas = (Coluna("Matrícula", T.INTEIRO), Coluna("Nome"),
               Coluna("Cargo"), Coluna("Setor"), Coluna("Vínculo"),
               Coluna("Papel"), Coluna("Admissão", T.DATA),
               Coluna("Desligamento", T.DATA), Coluna("Situação"),
               Coluna("Salário", T.DINHEIRO),
               Coluna("Anos de casa", T.INTEIRO))
    linhas = [(f.matricula, f.nome, f.cargo.nome, f.setor.nome,
               f.vinculo.tipo(), f.papel(), f.data_admissao,
               f.data_desligamento, "ativo" if f.ativo else "desligado",
               f.salario, f.tempo_de_casa(hoje))
              for f in empresa.funcionarios()]
    return Relatorio("Funcionários", colunas, linhas,
                     "Use o filtro do cabeçalho para ver só um setor, "
                     "um vínculo ou só os ativos.")


def holerites(empresa: Empresa) -> Relatorio:
    """Cada holerite de cada folha, um por linha."""

    colunas = (Coluna("Competência"), Coluna("Folha"),
               Coluna("Situação"), Coluna("Matrícula", T.INTEIRO),
               Coluna("Nome"), Coluna("Setor"), Coluna("Cargo"),
               Coluna("Vínculo"), Coluna("Proventos", T.DINHEIRO),
               Coluna("Descontos", T.DINHEIRO),
               Coluna("Líquido", T.DINHEIRO), Coluna("FGTS", T.DINHEIRO))
    linhas = [(str(folha.competencia), folha.tipo.value,
               folha.status.value, h.matricula, h.nome, h.setor, h.cargo,
               h.vinculo, h.total_proventos(), h.total_descontos(),
               h.liquido(), h.total_encargos())
              for folha in empresa.folhas() for h in folha.holerites()]
    return Relatorio("Holerites", colunas, linhas,
                     "Um holerite por linha: dá para montar uma tabela "
                     "dinâmica por mês, setor ou pessoa.")


def indicadores(empresa: Empresa, relatorios: RelatoriosRH,
                hoje: date) -> list[tuple[str, object, TipoColuna]]:
    """Os números do resumo: (nome, valor, tipo)."""

    ativos = empresa.funcionarios_ativos()
    lista = [("Funcionários ativos", len(ativos), T.INTEIRO)]
    if ativos:
        media = sum((f.salario for f in ativos), Decimal("0")) / len(ativos)
        lista.append(("Salário médio", media, T.DINHEIRO))
    inicio_do_ano = date(hoje.year, 1, 1)
    if hoje > inicio_do_ano:
        giro = relatorios.rotatividade(inicio_do_ano, hoje).linhas[0]
        lista += [(f"Admissões em {hoje.year}", giro[0], T.INTEIRO),
                  (f"Desligamentos em {hoje.year}", giro[1], T.INTEIRO),
                  (f"Rotatividade em {hoje.year}", giro[4], T.PERCENTUAL)]
    mensais = empresa.folhas(TipoFolha.MENSAL)
    if mensais:
        ultima = mensais[-1]
        lista += [(f"Custo da folha de {ultima.competencia}",
                   ultima.custo_total(), T.DINHEIRO),
                  (f"Líquido pago em {ultima.competencia}",
                   ultima.total_liquido(), T.DINHEIRO),
                  (f"FGTS de {ultima.competencia}",
                   ultima.total_encargos(), T.DINHEIRO)]
    beneficios = relatorios.custo_dos_beneficios()
    if beneficios.linhas:
        lista.append(("Benefícios pagos pela empresa (mês)",
                      sum(beneficios.coluna("Empresa paga"),
                          Decimal("0")), T.DINHEIRO))
    notas = [f.avaliacao_do_ano(hoje.year - 1) for f in ativos]
    notas = [int(a.nota) for a in notas if a is not None]
    if notas:
        lista.append((f"Nota média de {hoje.year - 1}",
                      Decimal(sum(notas)) / len(notas), T.DECIMAL))
    lista.append(("Vagas abertas",
                  len(empresa.vagas(StatusVaga.ABERTA)), T.INTEIRO))
    return lista


def escrever_resumo(aba: Worksheet, empresa: Empresa,
                    lista: list[tuple[str, object, TipoColuna]],
                    agora: datetime):
    """O título, a data e a tabela de indicadores."""

    aba.cell(1, 1, f"Painel de RH: {empresa.nome}").font = Font(
        size=18, bold=True, color=AZUL)
    aba.cell(2, 1, f"Gerado em {agora:%d/%m/%Y} às {agora:%H:%M}").font = \
        Font(italic=True, color=CINZA)
    for numero, titulo in enumerate(("Indicador", "Valor"), start=1):
        celula = aba.cell(4, numero, titulo)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor=AZUL)
    for linha, (nome, valor, tipo) in enumerate(lista, start=5):
        aba.cell(linha, 1, nome).border = Border(bottom=FINA)
        celula = aba.cell(linha, 2, valor_para_excel(valor, tipo))
        celula.number_format = FORMATOS[tipo]
        celula.font = Font(bold=True, size=12, color=AZUL)
        celula.alignment = Alignment(horizontal="right")
        celula.border = Border(bottom=FINA)
        if linha % 2:
            for coluna in (1, 2):
                aba.cell(linha, coluna).fill = PatternFill(
                    "solid", fgColor=CINZA_CLARO)
    aba.column_dimensions["A"].width = 38
    aba.column_dimensions["B"].width = 18


def aba_com_relatorio(planilha: Workbook, relatorio: Relatorio,
                      nome: str | None = None) -> tuple:
    """Cria uma aba com o relatório e o gráfico dele.

    Devolve (aba, relatório, linha do cabeçalho, última linha de
    dados), para o resumo poder fazer gráficos com os mesmos dados.
    """

    aba = planilha.create_sheet(nome_da_aba(nome or relatorio.titulo))
    cabecalho, ultima, _ = escrever_relatorio(aba, relatorio)
    grafico = criar_grafico(aba, relatorio, cabecalho, ultima)
    if grafico is not None:
        coluna = get_column_letter(len(relatorio.colunas) + 2)
        aba.add_chart(grafico, f"{coluna}{cabecalho}")
    return aba, relatorio, cabecalho, ultima


def gerar_painel(empresa: Empresa, pasta: Path,
                 agora: datetime | None = None) -> Path:
    """Monta a planilha completa e devolve o caminho do arquivo."""

    agora = agora or datetime.now()
    hoje = agora.date()
    relatorios = RelatoriosRH(empresa)
    planilha = Workbook()
    resumo = planilha.active
    resumo.title = "Resumo"
    escrever_resumo(resumo, empresa,
                    indicadores(empresa, relatorios, hoje), agora)

    aba_com_relatorio(planilha, cadastro(empresa, hoje))
    aba_com_relatorio(planilha, holerites(empresa))
    quadro = relatorios.quadro_de_pessoal()
    abas = {"quadro": aba_com_relatorio(planilha, quadro)}
    aba_com_relatorio(planilha, relatorios.salarios_por_cargo())
    mensais = empresa.folhas(TipoFolha.MENSAL)
    if mensais:
        ultima = mensais[-1].competencia
        abas["setores"] = aba_com_relatorio(
            planilha, relatorios.custo_por_setor(ultima),
            "Folha por setor")
        abas["evolucao"] = aba_com_relatorio(
            planilha, relatorios.evolucao_da_folha())
    aba_com_relatorio(planilha, relatorios.custo_dos_beneficios(),
                      "Benefícios")
    for ano in (hoje.year - 1, hoje.year):
        aba_com_relatorio(planilha, relatorios.desempenho_por_setor(ano))
    aba_com_relatorio(planilha,
                      relatorios.distribuicao_das_notas(hoje.year - 1),
                      f"Notas de {hoje.year - 1}")
    aba_com_relatorio(planilha, relatorios.ferias_a_vencer(hoje, 90),
                      "Férias a vencer")
    aba_com_relatorio(planilha, relatorios.funil_de_recrutamento(),
                      "Recrutamento")
    _graficos_do_resumo(resumo, abas)

    caminho = preparar(pasta, nome_de_arquivo(hoje))
    planilha.save(caminho)
    return caminho


def _graficos_do_resumo(resumo: Worksheet, abas: dict):
    """Repete no resumo os gráficos principais, lado a lado.

    Os gráficos apontam para os dados das outras abas: é o mesmo
    gráfico, criado de novo para morar em outro lugar.
    """

    lugares = {"evolucao": "D4", "setores": "D24", "quadro": "M24"}
    for chave, celula in lugares.items():
        if chave not in abas:
            continue
        aba, relatorio, cabecalho, ultima = abas[chave]
        grafico = criar_grafico(aba, relatorio, cabecalho, ultima)
        if grafico is not None:
            if chave == "evolucao":
                grafico.width = 26
            resumo.add_chart(grafico, celula)
