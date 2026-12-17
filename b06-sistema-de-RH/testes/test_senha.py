import pytest

from rh.excecoes import SenhaInvalida
from rh.senha import conferir_senha, gerar_hash, validar_senha


def test_guarda_o_hash_e_nao_a_senha():
    guardada = gerar_hash("segredo1")
    assert "segredo1" not in str(guardada)
    assert set(guardada) == {"sal", "iteracoes", "hash"}


def test_confere_so_a_senha_certa():
    guardada = gerar_hash("segredo1")
    assert conferir_senha("segredo1", guardada)
    assert not conferir_senha("segredo2", guardada)
    assert not conferir_senha("", guardada)


def test_mesma_senha_hashes_diferentes():
    # O sal aleatório muda o hash, mesmo com a mesma senha.
    assert gerar_hash("segredo1")["hash"] != gerar_hash("segredo1")["hash"]


@pytest.mark.parametrize("senha", ["", "12345", " segredo", "segredo "])
def test_senhas_que_nao_valem(senha):
    with pytest.raises(SenhaInvalida):
        validar_senha(senha)
