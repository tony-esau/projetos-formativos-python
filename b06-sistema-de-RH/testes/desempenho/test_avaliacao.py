from dataclasses import FrozenInstanceError
from datetime import date

import pytest

from rh.desempenho.avaliacao import Avaliacao, Nota
from rh.excecoes import AvaliacaoInvalida

DIA = date(2026, 12, 10)


def test_nota_e_um_inteiro():
    assert Nota.ACIMA_DO_ESPERADO == 4
    assert Nota.EXCEPCIONAL > Nota.DENTRO_DO_ESPERADO
    assert sum([Nota(3), Nota(4)]) / 2 == 3.5
    assert Nota.INSATISFATORIA.descricao == "Insatisfatória"


@pytest.mark.parametrize("nota, pede", [(1, True), (2, True), (3, False),
                                        (4, False), (5, True)])
def test_quais_notas_pedem_comentario(nota, pede):
    assert Nota(nota).pede_comentario() is pede


def test_avaliacao_converte_a_nota_e_limpa_o_comentario():
    avaliacao = Avaliacao(DIA, 4, 2, "  Bom trabalho  ")
    assert avaliacao.nota is Nota.ACIMA_DO_ESPERADO
    assert avaliacao.comentario == "Bom trabalho"
    assert avaliacao.ano == 2026
    assert str(avaliacao) == "2026: nota 4 (acima do esperado)"


@pytest.mark.parametrize("nota", [0, 6, "4"])
def test_nota_fora_da_escala(nota):
    with pytest.raises(AvaliacaoInvalida, match="1 a 5"):
        Avaliacao(DIA, nota, 2)


@pytest.mark.parametrize("nota", [1, 2, 5])
def test_nota_extrema_sem_comentario(nota):
    with pytest.raises(AvaliacaoInvalida, match="comentário"):
        Avaliacao(DIA, nota, 2, "   ")


def test_nota_media_sem_comentario_pode():
    assert Avaliacao(DIA, 3, 2).comentario == ""


def test_avaliacao_nao_muda():
    avaliacao = Avaliacao(DIA, 3, 2)
    with pytest.raises(FrozenInstanceError):
        avaliacao.nota = Nota.EXCEPCIONAL
