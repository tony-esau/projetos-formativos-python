import pytest

from rh.excecoes import TransicaoDeStatusInvalida
from rh.solicitacao import Solicitacao, StatusSolicitacao


@pytest.fixture
def pedido():
    return Solicitacao()


def test_nasce_pendente_e_ativa(pedido):
    assert pedido.status is StatusSolicitacao.PENDENTE
    assert pedido.ativa
    assert pedido.decidido_por is None


def test_aprovar_guarda_quem_e_quando(pedido):
    pedido.aprovar(por=4)
    assert pedido.status is StatusSolicitacao.APROVADA
    assert pedido.ativa
    assert pedido.decidido_por == 4
    assert pedido.decidido_em is not None


def test_recusar_exige_motivo(pedido):
    with pytest.raises(TransicaoDeStatusInvalida):
        pedido.recusar("   ")
    assert pedido.status is StatusSolicitacao.PENDENTE
    pedido.recusar(" Fechamento do trimestre ", por=4)
    assert pedido.motivo_recusa == "Fechamento do trimestre"
    assert not pedido.ativa


def test_aprovada_pode_ser_cancelada(pedido):
    pedido.aprovar()
    pedido.cancelar()
    assert pedido.status is StatusSolicitacao.CANCELADA


@pytest.mark.parametrize("primeiro, segundo", [
    ("aprovar", "aprovar"),
    ("aprovar", "recusar"),
    ("recusar", "aprovar"),
    ("recusar", "cancelar"),
    ("cancelar", "aprovar"),
    ("cancelar", "cancelar"),
])
def test_caminhos_proibidos(pedido, primeiro, segundo):
    def fazer(acao):
        """Chama a ação pelo nome, com motivo quando é recusa."""

        if acao == "recusar":
            pedido.recusar("motivo")
        else:
            getattr(pedido, acao)()

    fazer(primeiro)
    status = pedido.status
    with pytest.raises(TransicaoDeStatusInvalida):
        fazer(segundo)
    assert pedido.status is status
