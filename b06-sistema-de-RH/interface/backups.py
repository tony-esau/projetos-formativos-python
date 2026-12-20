"""As telas de backup: fazer um na hora e restaurar um antigo."""

from pathlib import Path

from rh.armazenamento import backup

from interface import entrada, tela


class DadosRestaurados(Exception):
    """Avisa ao programa principal que o arquivo foi trocado.

    Não é um ErroRH: os menus não a seguram, e ela sobe até o main, que
    carrega a empresa de novo e volta para a tela de entrada. Assim,
    nenhum menu salva por cima os dados antigos que ainda estão na
    memória.
    """


def fazer_agora(arquivo: Path):
    """Faz um backup na hora."""

    novo = backup.fazer_backup(arquivo)
    tela.sucesso(f"Backup feito: {novo}")
    tela.info("Pasta:")
    tela.caminho(str(novo.caminho.parent))


def mostrar_backups(arquivo: Path):
    """Lista os backups guardados."""

    backups = backup.listar(arquivo)
    if not backups:
        tela.info("Ainda não há backups.")
        return
    tela.secao(f"Backups ({len(backups)})")
    for item in backups:
        tela.info(str(item))
    tela.texto()
    tela.info(f"Ficam guardados os {backup.MANTER} mais recentes. Um é "
              f"feito sozinho na primeira entrada de cada dia.")


def restaurar(arquivo: Path):
    """Escolhe um backup e volta os dados para ele."""

    escolhido = entrada.escolher_item("Backups", backup.listar(arquivo),
                                      cancelar="Voltar")
    if escolhido is None:
        return
    tela.texto()
    tela.aviso(f"Os dados vão voltar para {escolhido}. O que foi feito "
               f"depois disso sai do sistema.")
    tela.info("O estado de agora fica guardado como mais um backup, para "
              "dar para desfazer.")
    if not entrada.confirmar("\nRestaurar este backup?"):
        return
    seguranca = backup.restaurar(escolhido, arquivo)
    tela.sucesso(f"Dados restaurados. O estado anterior ficou no backup "
                 f"de {seguranca}.")
    tela.info("A sessão volta para a tela de entrada, já com os dados "
              "restaurados.")
    entrada.pausar()
    raise DadosRestaurados()
