import pytest

from rh.excecoes import (CargoNaoEncontrado, CpfDuplicado, CpfInvalido,
                         EmailInvalido, ErroRH, FaixaSalarialInvalida,
                         FuncionarioDesligado, FuncionarioNaoEncontrado,
                         MatriculaDuplicada, NomeDuplicado,
                         PapelInvalido, SalarioForaDaFaixa, SetorNaoEncontrado,
                         TelefoneInvalido)

EXCECOES = [CpfInvalido, EmailInvalido, TelefoneInvalido, CpfDuplicado,
            FaixaSalarialInvalida, SalarioForaDaFaixa, FuncionarioDesligado,
            FuncionarioNaoEncontrado, MatriculaDuplicada, NomeDuplicado,
            SetorNaoEncontrado, CargoNaoEncontrado, PapelInvalido]


@pytest.mark.parametrize("excecao", EXCECOES)
def test_toda_excecao_e_um_erro_rh(excecao):
    assert issubclass(excecao, ErroRH)


@pytest.mark.parametrize("excecao", EXCECOES)
def test_except_erro_rh_captura_todas(excecao):
    try:
        raise excecao("mensagem de teste")
    except ErroRH as erro:
        assert str(erro) == "mensagem de teste"


def test_erro_rh_nao_captura_erros_de_programacao():
    with pytest.raises(TypeError):
        try:
            raise TypeError("erro de programação")
        except ErroRH:
            pass