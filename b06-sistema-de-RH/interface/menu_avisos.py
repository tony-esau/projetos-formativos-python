"""A tela de avisos: os alertas das rotinas automáticas."""

from collections import Counter

from rh.pessoas.funcionario import Funcionario
from rh.rotinas.alerta import Alerta

from interface import tela
from interface.estilo import pintar, simbolo


def mostrar_avisos(alertas: list[Alerta],
                   usuario: Funcionario | None = None):
    """Mostra os alertas agrupados por tipo.

    Com o usuário, as novidades dele ficam marcadas como lidas e não
    aparecem na próxima entrada. As pendências continuam até serem
    resolvidas.
    """

    if usuario is not None:
        novidades = {a.chave for a in alertas
                     if a.pessoal and a.matricula == usuario.matricula}
        usuario.marcar_como_lidos(novidades)
    if not alertas:
        tela.sucesso("Nenhum aviso. Está tudo em dia.")
        return
    # Counter conta os alertas de cada tipo, para o título do grupo.
    quantos = Counter(a.tipo for a in alertas)
    tipo_atual = None
    for alerta in alertas:
        # Os alertas vêm ordenados por tipo: um título a cada tipo novo.
        if alerta.tipo is not tipo_atual:
            tipo_atual = alerta.tipo
            tela.secao(f"{tipo_atual.value} ({quantos[tipo_atual]})")
        # Novidade em azul-claro; pendência em amarelo.
        if alerta.pessoal:
            marca = pintar(simbolo("info"), "ciano")
        else:
            marca = pintar(simbolo("aviso"), "negrito", "amarelo")
        tela.item(marca, alerta.mensagem)


def texto_da_opcao(alertas: list[Alerta]) -> str:
    """'Avisos (3)' ou 'Avisos (nenhum)'."""

    return f"Avisos ({len(alertas) or 'nenhum'})"
