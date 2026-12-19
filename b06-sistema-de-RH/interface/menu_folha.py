"""As telas da folha: vínculo, simulação, holerites e folhas do mês."""

from decimal import Decimal

from rh.excecoes import TabelaFiscalNaoEncontrada
from rh.folha.folha_pagamento import FolhaDePagamento, StatusFolha
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import ItemHolerite, TipoItem
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VINCULOS, Vinculo
from rh.formatacao import formatar_moeda
from rh.organizacao.empresa import Empresa
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gerente_rh import GerenteRH

from interface import entrada, tela
from interface.documentos import folha_em_pdf, oferecer_pdf_do_holerite
from interface.estilo import pintar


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
    return itens + vinculo.encargos(bruto)


def mostrar_itens(itens: list[ItemHolerite]):
    """Os itens como num holerite de papel: proventos numa coluna,
    descontos na outra, e o líquido em destaque no fim."""

    def soma(tipo: TipoItem) -> Decimal:
        """O total de um tipo de item."""

        return sum((i.valor for i in itens if i.tipo is tipo), Decimal("0"))

    linhas = [[item.descricao,
               formatar_moeda(item.valor)
               if item.tipo is TipoItem.PROVENTO else "",
               formatar_moeda(item.valor)
               if item.tipo is TipoItem.DESCONTO else ""]
              for item in itens if item.tipo is not TipoItem.ENCARGO]
    proventos, descontos = soma(TipoItem.PROVENTO), soma(TipoItem.DESCONTO)
    linhas.append(["Totais", formatar_moeda(proventos),
                   formatar_moeda(descontos)])
    # A descrição cresce com o texto mais longo (a rescisão tem itens
    # compridos), até 50 letras.
    largura = min(50, max([34, *(len(linha[0]) for linha in linhas)]))
    tela.tabela([("Descrição", largura), ("Proventos", 15),
                 ("Descontos", 15)], linhas)
    liquido = pintar(formatar_moeda(proventos - descontos), "negrito",
                     "verde")
    tela.texto()
    tela.ficha([("Líquido a receber", liquido)])
    for item in itens:
        if item.tipo is TipoItem.ENCARGO:
            tela.info(f"{item.descricao}: {formatar_moeda(item.valor)} "
                      f"(a empresa deposita, fora do líquido).")


def simular_liquido(funcionario: Funcionario, ano: int | None = None):
    """Mostra uma estimativa do salário líquido do mês."""

    ano = ano or entrada.hoje().year
    # Para uma estimativa, as tabelas do ano anterior servem enquanto
    # as do ano ainda não saem.
    tabelas = TabelasFiscais.mais_recente_ate(ano)
    tela.secao(f"Estimativa de {funcionario.nome}")
    tela.ficha([("Vínculo", str(funcionario.vinculo)),
                ("Dependentes (IRRF)", str(funcionario.dependentes_ir)),
                ("Tabelas", str(tabelas.ano))])
    if tabelas.ano != ano:
        tela.aviso(f"As tabelas de {ano} ainda não saíram: a conta usa "
                   f"as de {tabelas.ano}.")
    tela.texto()
    mostrar_itens(itens_do_mes(funcionario, tabelas))
    tela.info("Estimativa de um mês cheio, sem faltas nem horas extras.")


def escolher_vinculo() -> Vinculo | None:
    """Mostra os vínculos e devolve um objeto do escolhido."""

    # VINCULOS guarda as classes; o objeto é criado depois da escolha.
    classe = entrada.escolher_item("Vínculo", list(VINCULOS.values()),
                                   lambda c: c().tipo())
    return classe() if classe else None


# ---------------- holerites e folhas ----------------
def mostrar_holerite(holerite: Holerite):
    """Mostra o cabeçalho e as linhas de um holerite."""

    tipo = "" if holerite.tipo is TipoFolha.MENSAL \
        else f" ({holerite.tipo.value})"
    tela.texto()
    tela.caixa([pintar(f"{holerite.nome}, matrícula "
                       f"{holerite.matricula}", "negrito"),
                f"{holerite.cargo} no setor {holerite.setor}, vínculo "
                f"{holerite.vinculo}"],
               titulo=f"Holerite de {holerite.competencia}{tipo}",
               largura_total=min(tela.largura() - 2, 72))
    mostrar_itens(holerite.itens())


def meus_holerites(empresa: Empresa, funcionario: Funcionario):
    """Escolhe um dos holerites aprovados da pessoa e mostra."""

    holerite = entrada.escolher_item(
        "Holerites", empresa.holerites_de(funcionario.matricula),
        lambda h: str(h).replace(f": {h.nome},", ":"))
    if holerite is not None:
        tela.texto()
        mostrar_holerite(holerite)
        oferecer_pdf_do_holerite(holerite, empresa)


def aviso_de_quem_gera(usuario: AnalistaRH, empresa: Empresa) -> str:
    """O aviso para a gerente de RH antes de gerar a folha, ou "".

    A regra (quem gera não aprova) fica na classe GerenteRH. A classe
    não proíbe a gerente de gerar, porque ela também É uma analista
    (herda de AnalistaRH) e precisa poder fazer tudo o que uma analista
    faz. Isso é o Princípio da Substituição de Liskov: onde se espera
    uma AnalistaRH, uma GerenteRH tem de funcionar. O aviso, então,
    fica na interface: avisa sem proibir.
    """

    if not isinstance(usuario, GerenteRH):
        return ""
    outras = [f for f in empresa.funcionarios_ativos()
              if isinstance(f, GerenteRH) and f is not usuario]
    if outras:
        return ("Quem gera a folha não pode aprová-la: ela vai precisar "
                f"da aprovação de {outras[0].nome}.")
    return ("Quem gera a folha não pode aprová-la, e você é a única "
            "gerente de RH: ninguém poderia aprovar esta folha. O normal "
            "é um analista gerar e você aprovar.")


def gerar_folha(analista: AnalistaRH, empresa: Empresa | None = None):
    """Pergunta o mês e gera (ou refaz) a folha como rascunho."""

    aviso = aviso_de_quem_gera(analista, empresa) if empresa else ""
    if aviso:
        tela.texto(f"Atenção: {aviso}")
        if not entrada.confirmar("Gerar mesmo assim?"):
            return
    competencia = entrada.ler_competencia("Mês da folha")
    gerar_com_tabelas(lambda provisoria: analista.gerar_folha(
        competencia, provisoria=provisoria), competencia.ano)


def gerar_com_tabelas(gerar, ano: int):
    """Chama gerar(provisoria) e, se o ano não tem tabelas, oferece o
    rascunho provisório com as do ano anterior.

    gerar é uma função que recebe True ou False: assim, a mesma tela
    serve para a folha do mês e para o 13º.
    """

    try:
        folha = gerar(False)
    except TabelaFiscalNaoEncontrada as e:
        tela.texto(f"{e}\nAs tabelas novas saem por portaria no começo do "
                   f"ano. Dá para gerar um rascunho com as do ano anterior, "
                   f"para conferir os números, mas ele não poderá ser "
                   f"aprovado até ser refeito com as tabelas de {ano}.")
        if not entrada.confirmar("Gerar o rascunho provisório?"):
            return
        folha = gerar(True)
    tela.sucesso(f"{folha}. Líquido total de "
                 f"{formatar_moeda(folha.total_liquido())}.")
    tela.texto("Ela fica como rascunho até a gerência aprovar.")


def gerar_decimo_terceiro(analista: AnalistaRH,
                          empresa: Empresa | None = None):
    """Gera a 1ª ou a 2ª parcela do 13º."""

    aviso = aviso_de_quem_gera(analista, empresa) if empresa else ""
    if aviso:
        tela.texto(f"Atenção: {aviso}")
        if not entrada.confirmar("Gerar mesmo assim?"):
            return
    tela.texto("1ª parcela: em novembro, metade do 13º, sem descontos.\n"
               "2ª parcela: em dezembro, o restante, com INSS e IRRF.")
    ano = entrada.ler_inteiro("Ano", 2000, 2100)
    parcela = entrada.ler_inteiro("Parcela (1 ou 2)", 1, 2)
    gerar_com_tabelas(lambda provisoria: analista.gerar_decimo_terceiro(
        ano, parcela, provisoria=provisoria), ano)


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
    tela.texto()
    tela.tabela([("Matr.", 5), ("Nome", 22), ("Setor", 12),
                 ("Líquido", 14)],
                [[str(h.matricula), h.nome, h.setor,
                  formatar_moeda(h.liquido())] for h in folha.holerites()])
    tela.texto()
    tela.ficha([("Proventos", formatar_moeda(folha.total_proventos())),
                ("Descontos", formatar_moeda(folha.total_descontos())),
                ("Líquido", formatar_moeda(folha.total_liquido())),
                ("FGTS", formatar_moeda(folha.total_encargos())),
                ("Custo para a empresa",
                 formatar_moeda(folha.custo_total()))])
    matricula = entrada.ler_inteiro("\nVer o holerite da matrícula "
                                    "(0 volta)", minimo=0)
    holerite = folha.holerite_de(matricula) if matricula else None
    if holerite is not None:
        tela.texto()
        mostrar_holerite(holerite)
        oferecer_pdf_do_holerite(holerite, empresa)


def holerites_em_pdf(empresa: Empresa):
    """Escolhe uma folha e gera o PDF com todos os holerites dela."""

    folha = escolher_folha(empresa)
    if folha is not None:
        folha_em_pdf(folha, empresa)


def aprovar_folha(empresa: Empresa, gerente: GerenteRH):
    """Escolhe uma folha em rascunho e a aprova."""

    folha = escolher_folha(empresa, StatusFolha.RASCUNHO)
    if folha is not None and entrada.confirmar(
            f"Aprovar a {folha.nome()}? Depois disso ela não pode mais "
            f"ser refeita"):
        gerente.aprovar_folha(folha.competencia, folha.tipo)
        tela.sucesso(f"{folha.nome().capitalize()} aprovada.")


def marcar_como_paga(empresa: Empresa, analista: AnalistaRH):
    """Escolhe uma folha aprovada e registra o pagamento."""

    folha = escolher_folha(empresa, StatusFolha.APROVADA)
    if folha is not None and entrada.confirmar(
            f"Confirmar o pagamento da {folha.nome()}?"):
        analista.marcar_folha_como_paga(folha.competencia, folha.tipo)
        tela.sucesso(f"{folha.nome().capitalize()} marcada como paga.")
