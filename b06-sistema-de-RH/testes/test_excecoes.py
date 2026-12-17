import pytest

from rh.excecoes import (AfastamentoInvalido, ArquivoInvalido,
                         CandidatoNaoAprovado, CandidaturaDuplicada,
                         CandidaturaInvalida, VagaFechada,
                         VagaNaoEncontrada,
                         AvaliacaoInvalida, MetaInvalida,
                         TreinamentoInvalido,
                         BeneficioInvalido, PeriodoInvalido,
                         ReajusteInvalido,
                         CargoNaoEncontrado, CompetenciaInvalida,
                         CpfDuplicado, CpfInvalido, EmailInvalido, ErroRH,
                         FaixaSalarialInvalida, FeriasSemSaldo,
                         FolhaJaAprovada, FuncionarioDesligado,
                         FuncionarioNaoEncontrado, MatriculaDuplicada,
                         NomeDuplicado, PapelInvalido,
                         PeriodoDeFeriasInvalido, RegistroDePontoInvalido,
                         SalarioForaDaFaixa, SenhaIncorreta, SenhaInvalida,
                         SetorNaoEncontrado, SolicitacaoNaoEncontrada,
                         TabelaFiscalNaoEncontrada, TelefoneInvalido,
                         TransicaoDeStatusInvalida)

EXCECOES = [CpfInvalido, EmailInvalido, TelefoneInvalido, CpfDuplicado,
            FaixaSalarialInvalida, SalarioForaDaFaixa, FuncionarioDesligado,
            FuncionarioNaoEncontrado, MatriculaDuplicada, NomeDuplicado,
            SetorNaoEncontrado, CargoNaoEncontrado, PapelInvalido,
            SenhaInvalida, SenhaIncorreta, ArquivoInvalido,
            TransicaoDeStatusInvalida, SolicitacaoNaoEncontrada,
            FeriasSemSaldo, PeriodoDeFeriasInvalido,
            RegistroDePontoInvalido, AfastamentoInvalido,
            TabelaFiscalNaoEncontrada, FolhaJaAprovada,
            CompetenciaInvalida, BeneficioInvalido, ReajusteInvalido,
            PeriodoInvalido, AvaliacaoInvalida, MetaInvalida,
            TreinamentoInvalido, VagaNaoEncontrada, VagaFechada,
            CandidaturaDuplicada, CandidaturaInvalida, CandidatoNaoAprovado]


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
