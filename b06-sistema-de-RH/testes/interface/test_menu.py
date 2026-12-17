from rh.excecoes import ErroRH

from interface.menu import Opcao, rodar_menu


def test_chama_a_acao_escolhida_e_volta(digitar):
    chamadas = []
    opcoes = [Opcao("Um", lambda: chamadas.append(1)),
              Opcao("Dois", lambda: chamadas.append(2))]
    # escolhe 2, Enter da pausa, escolhe 1, Enter, 0 para voltar
    digitar("2", "", "1", "", "0")
    rodar_menu("Teste", opcoes)
    assert chamadas == [2, 1]


def test_erro_rh_vira_mensagem(digitar, capsys):
    def falhar():
        """Uma ação que sempre falha com um erro de regra."""

        raise ErroRH("regra quebrada")

    digitar("1", "", "0")
    rodar_menu("Teste", [Opcao("Falhar", falhar)])
    assert "[erro] regra quebrada" in capsys.readouterr().out


def test_submenu_nao_pausa(digitar):
    chamadas = []
    digitar("1", "0")
    rodar_menu("Teste", [Opcao("Sub", lambda: chamadas.append("sub"),
                               submenu=True)])
    assert chamadas == ["sub"]


def test_texto_de_sair(digitar, capsys):
    digitar("0")
    rodar_menu("Teste", [], sair="Sair")
    assert "0. Sair" in capsys.readouterr().out


def test_depois_so_roda_quando_a_acao_da_certo(digitar):
    salvou = []

    def falhar():
        """Uma ação que sempre falha com um erro de regra."""

        raise ErroRH("não")

    opcoes = [Opcao("Certa", lambda: None), Opcao("Errada", falhar)]
    digitar("1", "", "2", "", "0")
    rodar_menu("Teste", opcoes, depois=lambda: salvou.append(True))
    assert salvou == [True]
