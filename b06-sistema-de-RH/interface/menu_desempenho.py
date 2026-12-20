"""As telas de desempenho: avaliações, metas e treinamentos."""

from rh.desempenho.avaliacao import Nota
from rh.excecoes import FuncionarioNaoEncontrado
from rh.formatacao import formatar_data
from rh.organizacao.empresa import Empresa
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.lider import Lider

from interface import entrada, tela
from interface.menu import Opcao


def nome_de(matricula: int | None, empresa: Empresa | None) -> str:
    """O nome de quem tem a matrícula, ou 'matr. N' sem a empresa."""

    if matricula is None:
        return "-"
    if empresa is not None:
        try:
            return empresa.buscar_por_matricula(matricula).nome
        except FuncionarioNaoEncontrado:
            pass
    return f"matr. {matricula}"


def mostrar_desempenho(funcionario: Funcionario,
                       empresa: Empresa | None = None):
    """Avaliações, metas e treinamentos de uma pessoa."""

    hoje = entrada.hoje()
    tela.secao("Avaliações")
    tela.tabela([("Ano", 4), ("Nota", 24), ("Avaliador", 18),
                 ("Comentário", 30)],
                [[str(a.ano), f"{a.nota.value} ({a.nota.descricao})",
                  nome_de(a.avaliador, empresa), a.comentario or "-"]
                 for a in funcionario.avaliacoes()])
    tela.secao("Metas")
    tela.tabela([("Prazo", 10), ("Meta", 34), ("Situação", 16)],
                [[formatar_data(m.prazo), m.descricao,
                  "Atrasada" if m.atrasada(hoje) else m.status.value]
                 for m in funcionario.metas()])
    tela.secao("Treinamentos")
    tela.tabela([("Data", 10), ("Treinamento", 34), ("Horas", 5)],
                [[formatar_data(t.concluido_em), t.nome,
                  str(t.carga_horaria)]
                 for t in funcionario.treinamentos()])
    tela.texto(f"\nHoras de treinamento em {hoje.year}: "
               f"{funcionario.horas_de_treinamento(hoje.year)}")


def escolher_liderado(lider: Lider) -> Funcionario | None:
    """Mostra as pessoas que o líder avalia e devolve a escolhida."""

    return entrada.escolher_item(
        "Pessoas", lider.liderados(),
        lambda f: f"{f.nome} ({f.cargo.nome}, {f.setor.nome})")


def mostrar_escala():
    """A escala de notas, para quem vai avaliar."""

    tela.secao("Escala")
    for nota in Nota:
        aviso = " (pede comentário)" if nota.pede_comentario() else ""
        tela.texto(f"  {nota.value}. {nota.descricao}{aviso}")


def avaliar(lider: Lider):
    """Escolhe um liderado e registra a avaliação do ano."""

    funcionario = escolher_liderado(lider)
    if funcionario is None:
        return
    mostrar_escala()
    nota = Nota(entrada.ler_inteiro("\nNota", 1, 5))
    if nota.pede_comentario():
        comentario = entrada.ler_texto("Comentário (obrigatório)")
    else:
        comentario = entrada.ler_texto("Comentário (Enter = sem)",
                                       obrigatorio=False) or ""
    avaliacao = lider.avaliar(funcionario, nota, comentario,
                              entrada.hoje())
    tela.sucesso(f"{funcionario.nome}: {avaliacao}.")


def definir_meta(lider: Lider):
    """Combina uma meta nova com um liderado."""

    funcionario = escolher_liderado(lider)
    if funcionario is None:
        return
    descricao = entrada.ler_texto("Meta")
    prazo = entrada.ler_data("Prazo")
    meta = lider.definir_meta(funcionario, descricao, prazo,
                              entrada.hoje())
    tela.sucesso(f"Meta de {funcionario.nome}: {meta}.")


def concluir_meta(lider: Lider):
    """Escolhe uma meta em andamento e diz se foi atingida."""

    par = entrada.escolher_item(
        "Metas em andamento", lider.metas_dos_liderados(),
        lambda par: f"{par[0].nome}: {par[1]}")
    if par is None:
        return
    funcionario, meta = par
    atingida = entrada.confirmar("A meta foi atingida?")
    lider.concluir_meta(funcionario, meta, atingida, entrada.hoje())
    tela.sucesso(f"Meta concluída: {meta}.")


def falta_avaliar(lider: Lider):
    """Os liderados que ainda não têm a avaliação deste ano."""

    ano = entrada.hoje().year
    tela.secao(f"Sem avaliação em {ano}")
    tela.tabela([("Nome", 26), ("Setor", 16)],
                [[f.nome, f.setor.nome] for f in lider.sem_avaliacao(ano)])


def ver_desempenho_de_liderado(lider: Lider, empresa: Empresa | None):
    """Escolhe um liderado e mostra o desempenho dele."""

    funcionario = escolher_liderado(lider)
    if funcionario is not None:
        mostrar_desempenho(funcionario, empresa)


def opcoes_de_lider(lider: Lider, empresa: Empresa | None = None,
                    quem: str = "da equipe") -> list[Opcao]:
    """As opções de desempenho de um líder (Gestor ou GerenteRH).

    quem muda só o texto: 'da equipe' para o gestor, 'de quem não tem
    gestor' para a gerente de RH.
    """

    return [
        Opcao(f"Avaliar alguém {quem}", lambda: avaliar(lider)),
        Opcao(f"Definir meta para alguém {quem}",
              lambda: definir_meta(lider)),
        Opcao("Concluir uma meta", lambda: concluir_meta(lider)),
        Opcao("Quem falta avaliar este ano", lambda: falta_avaliar(lider)),
        Opcao(f"Ver o desempenho de alguém {quem}",
              lambda: ver_desempenho_de_liderado(lider, empresa)),
    ]
