"""As telas de ponto: bater, ver o banco de horas e justificar faltas."""

from datetime import date, timedelta

from rh.formatacao import formatar_dia, formatar_horas
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gestor import Gestor

from interface import entrada, tela

DIAS_NA_TABELA = 14
DIAS_PARA_JUSTIFICAR = 60


def bater_ponto(funcionario: Funcionario):
    """Registra a próxima batida, com a hora de agora."""

    registro = funcionario.bater_ponto()
    tela.sucesso(f"{registro} registrada.")
    tela.texto("\nBatidas de hoje: " + ", ".join(
             str(r) for r in funcionario.registros_ponto(entrada.hoje())))


def linhas_do_ponto(funcionario: Funcionario, fim: date,
                    dias: int = DIAS_NA_TABELA) -> list[list[str]]:
    """As linhas da tabela de ponto, do dia mais antigo ao mais novo."""

    linhas = []
    faltas = set(funcionario.faltas(fim - timedelta(days=dias), fim))
    for n in range(dias, -1, -1):
        dia = fim - timedelta(days=n)
        batidas = " ".join(f"{r.quando:%H:%M}"
                           for r in funcionario.registros_ponto(dia))
        if dia in faltas:
            situacao = "FALTA"
        elif funcionario.dispensado(dia):
            situacao = "férias"
        elif dia.weekday() >= 5:
            situacao = "fim de semana"
        else:
            situacao = formatar_horas(funcionario.horas_trabalhadas(dia))
        linhas.append([formatar_dia(dia), batidas or "-", situacao])
    return linhas


def mostrar_ponto(funcionario: Funcionario):
    """Mostra as batidas das últimas semanas, o saldo e as faltas."""

    ontem = entrada.hoje() - timedelta(days=1)
    tela.tabela([("Dia", 10), ("Batidas", 24), ("Horas", 13)],
                linhas_do_ponto(funcionario, ontem))
    hoje = funcionario.registros_ponto(entrada.hoje())
    tela.texto("\nHoje: " + (", ".join(str(r) for r in hoje) or "sem batidas"))
    tela.texto(resumo_ponto(funcionario))


def resumo_ponto(funcionario: Funcionario) -> str:
    """Uma linha com o saldo do banco de horas e as faltas."""

    saldo = formatar_horas(funcionario.saldo_banco_de_horas(), sinal=True)
    return (f"Ponto: banco de horas {saldo}, "
            f"{len(funcionario.faltas())} falta(s) sem justificativa")


def justificar_falta(gestor: Gestor):
    """Escolhe alguém da equipe, uma falta recente e o motivo."""

    pessoa = entrada.escolher_item("Equipe", gestor.consultar_equipe(),
                                   lambda f: f.nome)
    if pessoa is None:
        return
    ontem = entrada.hoje() - timedelta(days=1)
    faltas = pessoa.faltas(ontem - timedelta(days=DIAS_PARA_JUSTIFICAR),
                           ontem)
    dia = entrada.escolher_item(f"Faltas de {pessoa.nome}", faltas,
                                lambda d: formatar_dia(d, com_ano=True))
    if dia is None:
        return
    motivo = entrada.ler_texto("Motivo")
    gestor.justificar_falta(pessoa, dia, motivo)
    tela.sucesso(f"Falta de {dia:%d/%m/%Y} justificada.")
