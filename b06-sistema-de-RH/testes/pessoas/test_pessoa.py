import pytest

from rh.excecoes import CpfInvalido, EmailInvalido, TelefoneInvalido
from rh.pessoas.pessoa import Pessoa


class PessoaDeTeste(Pessoa):
    """Pessoa concreta só para os testes, já que Pessoa é abstrata."""

    def papel(self):
        return "Teste"


@pytest.fixture
def ana():
    return PessoaDeTeste("  Ana Souza ", "529.982.247-25", "ana@gmail.com",
                         "(88) 99999-1234")


def test_nao_da_para_criar_uma_pessoa_direto():
    with pytest.raises(TypeError):
        Pessoa("Ana", "529.982.247-25")


def test_dados_guardados_ja_padronizados(ana):
    assert ana.nome == "Ana Souza"
    assert ana.cpf == "52998224725"
    assert ana.email == "ana@gmail.com"
    assert ana.telefone == "+5588999991234"


def test_email_e_telefone_sao_opcionais():
    bia = PessoaDeTeste("Bia", "111.444.777-35")
    assert bia.email is None
    assert bia.telefone is None


def test_cpf_invalido_impede_a_criacao():
    with pytest.raises(CpfInvalido):
        PessoaDeTeste("Ana", "123.456.789-00")


def test_cpf_e_so_de_leitura(ana):
    with pytest.raises(AttributeError):
        ana.cpf = "111.444.777-35"


def test_setter_valida_o_email(ana):
    with pytest.raises(EmailInvalido):
        ana.email = "ana@gmail"
    assert ana.email == "ana@gmail.com"


def test_atualizar_contato(ana):
    ana.atualizar_contato(telefone="+1 415 555 2671")
    assert ana.telefone == "+14155552671"
    assert ana.email == "ana@gmail.com"


def test_atualizar_contato_nao_muda_nada_se_um_for_invalido(ana):
    with pytest.raises(TelefoneInvalido):
        ana.atualizar_contato(email="nova@gmail.com", telefone="123")
    assert ana.email == "ana@gmail.com"
    assert ana.telefone == "+5588999991234"


def test_str_e_repr(ana):
    assert str(ana) == "Ana Souza (Teste)"
    assert repr(ana) == "PessoaDeTeste(nome='Ana Souza', cpf='529.982.247-25')"
