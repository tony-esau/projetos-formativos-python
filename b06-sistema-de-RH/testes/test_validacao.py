import pytest

from rh.excecoes import CpfInvalido, EmailInvalido, TelefoneInvalido
from rh.validacao import validar_cpf, validar_email, validar_telefone


@pytest.mark.parametrize("cpf, esperado", [
    ("529.982.247-25", "52998224725"),
    ("52998224725", "52998224725"),
    ("111.444.777-35", "11144477735"),
    (" 390.533.447-05 ", "39053344705"),
])
def test_cpf_valido(cpf, esperado):
    assert validar_cpf(cpf) == esperado


@pytest.mark.parametrize("cpf", [
    "", "123", "529.982.247-24", "529.982.247-15", "111.111.111-11",
    "000.000.000-00", "529982247", "5299822472a", "529-982-247-25",
    "abc.def.ghi-jk",
])
def test_cpf_invalido(cpf):
    with pytest.raises(CpfInvalido):
        validar_cpf(cpf)


@pytest.mark.parametrize("email", [
    "ana@gmail.com", "ana.souza+rh@empresa.com.br", " ana@ufca.edu.br ",
])
def test_email_valido(email):
    assert validar_email(email) == email.strip()


@pytest.mark.parametrize("email", ["", "ana", "ana@gmail", "ana @gmail.com"])
def test_email_invalido(email):
    with pytest.raises(EmailInvalido):
        validar_email(email)


@pytest.mark.parametrize("telefone, esperado", [
    ("(88) 99999-1234", "+5588999991234"),
    ("88 3521-1234", "+558835211234"),
    ("+55 (88) 99999-1234", "+5588999991234"),
    ("+1 (415) 555-2671", "+14155552671"),
])
def test_telefone_valido(telefone, esperado):
    assert validar_telefone(telefone) == esperado


@pytest.mark.parametrize("telefone", ["", "99999-1234", "(88 99999-1234",
                                      "88.99999.1234"])
def test_telefone_invalido(telefone):
    with pytest.raises(TelefoneInvalido):
        validar_telefone(telefone)
