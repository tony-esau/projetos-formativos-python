"""A tela de avisos: os alertas das rotinas automáticas."""

from rh.rotinas.alerta import Alerta

from interface import tela


def mostrar_avisos(alertas: list[Alerta]):
    """Mostra os alertas agrupados por tipo."""

    if not alertas:
        print("Nenhum aviso. Está tudo em dia.")
        return
    tipo_atual = None
    for alerta in alertas:
        # Os alertas vêm ordenados por tipo: um título a cada tipo novo.
        if alerta.tipo is not tipo_atual:
            tipo_atual = alerta.tipo
            tela.secao(tipo_atual.value)
        print(f"  {alerta.mensagem}")


def texto_da_opcao(alertas: list[Alerta]) -> str:
    """'Avisos (3)' ou 'Avisos (nenhum)'."""

    return f"Avisos ({len(alertas) or 'nenhum'})"
