from datetime import date

import pytest

from rh.desempenho.treinamento import Treinamento
from rh.excecoes import TreinamentoInvalido


def test_treinamento():
    t = Treinamento(" Excel avançado ", 20, date(2026, 11, 10), 2)
    assert t.nome == "Excel avançado"
    assert str(t) == "Excel avançado, 20 h, concluído em 10/11/2026"


@pytest.mark.parametrize("nome, horas", [("", 8), ("x", 0), ("x", -2),
                                         ("x", 2.5)])
def test_treinamento_invalido(nome, horas):
    with pytest.raises(TreinamentoInvalido):
        Treinamento(nome, horas, date(2026, 11, 10))
