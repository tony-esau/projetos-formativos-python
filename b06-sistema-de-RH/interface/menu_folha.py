"""As telas da folha: vínculo, simulação, holerites e folhas do mês."""

from datetime import date
from decimal import Decimal

from rh.folha.folha_pagamento import FolhaDePagamento, StatusFolha
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import ItemHolerite, TipoItem
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.vinculo import VINCULOS, Vinculo
from rh.formatacao import formatar_moeda
from rh.organizacao.empresa import Empresa
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gerente_rh import GerenteRH

from interface import entrada, tela


def itens_do_mes(funcionario: Funcionario,
                 tabelas: TabelasFiscais) -> list[ItemHolerite]:
    """Os proventos e os descontos de um mês sem faltas nem benefícios.

    Quem decide o que entra é o vínculo: esta função não sabe se a
    pessoa é CLT, estagiária ou PJ.
    """

    vinculo = funcionario.vinculo
    proventos = vinculo.proventos(funcionario.salario)
    bruto = sum((i.valor for i in proventos), Decimal("0"))
    itens = proventos + vinculo.descontos(bruto, tabelas,
                                          funcionario.dependentes_ir)
    for beneficio in funcionario.beneficios():
        itens += beneficio.descontos(funcionario.salario)
    return itens


def mostrar_itens(itens: list[ItemHolerite]):
    """Mostra os itens numa tabela, com os totais e o líquido."""

    linhas = []
    for item in itens:
        sinal = "+" if item.tipo is TipoItem.PROVENTO else "-"
        linhas.append([item.descricao,
                       f"{sinal} {formatar_moeda(item.valor)}"])
    tela.tabela([("Descrição", 26), ("Valor", 16)], linhas)
    proventos = sum((i.valor for i in itens
                     if i.tipo is TipoItem.PROVENTO), Decimal("0"))
    descontos = sum((i.valor for i in itens
                     if i.tipo is TipoItem.DESCONTO), Decimal("0"))
    print(f"\nProventos: {formatar_moeda(proventos)}")
    print(f"Descontos: {formatar_moeda(descontos)}")
    print(f"Líquido:   {formatar_moeda(proventos - descontos)}")


def simular_liquido(funcionario: Funcionario, ano: int | None = None):
    """Mostra uma estimativa do salário líquido do mês."""

    tabelas = TabelasFiscais.do_ano(ano or date.today().year)
    print(f"{funcionario.nome} · vínculo {funcionario.vinculo} · "
          f"tabelas de {tabelas.ano}\n")
    mostrar_itens(itens_do_mes(funcionario, tabelas))
    print(f"\nEstimativa de um mês cheio, sem faltas, com "
          f"{funcionario.dependentes_ir} dependente(s) para o IRRF.")


def escolher_vinculo() -> Vinculo | None:
    """Mostra os vínculos e devolve um objeto do escolhido."""

    # VINCULOS guarda as classes; o objeto é criado depois da escolha.
    classe = entrada.escolher_item("Vínculo", list(VINCULOS.values()),
                                   lambda c: c().tipo())
    return classe() if classe else None


# ---------------- holerites e folhas ----------------
def mostrar_holerite(holerite: Holerite):
    """Mostra o cabeçalho e as linhas de um holerite."""

    print(f"Holerite de {holerite.competencia}")
    print(f"{holerite.nome} · matrícula {holerite.matricula}")
    print(f"{holerite.cargo} · {holerite.setor} · vínculo "
          f"{holerite.vinculo}\n")
    mostrar_itens(holerite.itens())


def meus_holerites(empresa: Empresa, funcionario: Funcionario):
    """Escolhe um dos holerites aprovados da pessoa e mostra."""

    holerite = entrada.escolher_item(
        "Holerites", empresa.holerites_de(funcionario.matricula),
        lambda h: f"{h.competencia} · líquido {formatar_moeda(h.liquido())}")
    if holerite is not None:
        print()
        mostrar_holerite(holerite)


def gerar_folha(analista: AnalistaRH):
    """Pergunta o mês e gera (ou refaz) a folha como rascunho."""

    competencia = entrada.ler_competencia("Mês da folha")
    folha = analista.gerar_folha(competencia)
    tela.sucesso(f"{folha} · líquido total "
                 f"{formatar_moeda(folha.total_liquido())}")
    print("Ela fica como rascunho até a gerência aprovar.")


def escolher_folha(empresa: Empresa,
                   status: StatusFolha | None = None
                   ) -> FolhaDePagamento | None:
    """Mostra as folhas (só as de um status, se pedido) e devolve uma."""

    folhas = [f for f in empresa.folhas()
              if status is None or f.status is status]
    return entrada.escolher_item("Folhas", folhas)


def ver_folha(empresa: Empresa):
    """Mostra os totais de uma folha e, se quiser, um holerite dela."""

    folha = escolher_folha(empresa)
    if folha is None:
        return
    tela.secao(str(folha))
    tela.tabela([("Setor", 20), ("Total bruto", 16)],
                [[setor, formatar_moeda(total)]
                 for setor, total in folha.total_por_setor().items()])
    print()
    tela.tabela([("Matr.", 5), ("Nome", 22), ("Setor", 12),
                 ("Líquido", 14)],
                [[str(h.matricula), h.nome, h.setor,
                  formatar_moeda(h.liquido())] for h in folha.holerites()])
    print(f"\nProventos: {formatar_moeda(folha.total_proventos())} · "
          f"Descontos: {formatar_moeda(folha.total_descontos())} · "
          f"Líquido: {formatar_moeda(folha.total_liquido())}")
    matricula = entrada.ler_inteiro("\nVer o holerite da matrícula "
                                    "(0 volta)", minimo=0)
    holerite = folha.holerite_de(matricula) if matricula else None
    if holerite is not None:
        print()
        mostrar_holerite(holerite)


def aprovar_folha(empresa: Empresa, gerente: GerenteRH):
    """Escolhe uma folha em rascunho e a aprova."""

    folha = escolher_folha(empresa, StatusFolha.RASCUNHO)
    if folha is not None and entrada.confirmar(
            f"Aprovar a folha de {folha.competencia}? Depois disso ela "
            f"não pode mais ser refeita"):
        gerente.aprovar_folha(folha.competencia)
        tela.sucesso(f"Folha de {folha.competencia} aprovada.")


def marcar_como_paga(empresa: Empresa, analista: AnalistaRH):
    """Escolhe uma folha aprovada e registra o pagamento."""

    folha = escolher_folha(empresa, StatusFolha.APROVADA)
    if folha is not None and entrada.confirmar(
            f"Confirmar o pagamento da folha de {folha.competencia}?"):
        analista.marcar_folha_como_paga(folha.competencia)
        tela.sucesso(f"Folha de {folha.competencia} marcada como paga.")
