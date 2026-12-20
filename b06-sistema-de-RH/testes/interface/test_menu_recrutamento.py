import pytest

from interface import menu_funcionario, menu_recrutamento, menu_rh
from interface.menu import opcoes_de
from interface.exemplo import empresa_de_exemplo
from rh.recrutamento.candidatura import EtapaSeletiva as E
from rh.recrutamento.vaga import StatusVaga


@pytest.fixture
def empresa():
    return empresa_de_exemplo(completa=False)


@pytest.fixture
def davi(empresa):
    return empresa.buscar_por_matricula(2)


def test_ver_vaga_com_o_historico(digitar, empresa, capsys):
    digitar("1")
    menu_recrutamento.ver_vaga(empresa)
    saida = capsys.readouterr().out
    assert "João Pedro Alves (de fora)" in saida
    assert "Reprovada: Ainda sem experiência com Python" in saida


def test_abrir_vaga_pedida(digitar, empresa, davi):
    digitar("1", "s")                     # a vaga 3, a única solicitada
    menu_recrutamento.abrir_vaga_pedida(empresa, davi)
    assert empresa.buscar_vaga(3).status is StatusVaga.ABERTA


def test_criar_vaga(digitar, empresa, davi):
    digitar("6", "4", "Vender para o interior", "n")  # Vendedor, Vendas
    menu_recrutamento.criar_vaga(empresa, davi)
    vaga = empresa.vagas()[-1]
    assert (vaga.cargo.nome, vaga.setor.nome, vaga.interna) == \
        ("Vendedor", "Vendas", False)


def test_cadastrar_e_inscrever(digitar, empresa, davi):
    digitar("Lia Rocha", "650.384.917-66", "lia@email.com", "")
    menu_recrutamento.cadastrar_candidato(davi)
    # Vaga 1 (a única externa aberta); a Lia é a 2ª por nome.
    digitar("1", "2")
    menu_recrutamento.inscrever_candidato(empresa, davi)
    assert empresa.buscar_vaga(1).candidatura_de("65038491766")


def test_mover_ate_aprovar_e_contratar(digitar, empresa, davi, capsys):
    vaga = empresa.buscar_vaga(1)
    joao = vaga.candidaturas()[0]
    # Vaga 1, João (1º em andamento), Aprovada (1ª opção), sem obs.
    digitar("1", "1", "1", "")
    menu_recrutamento.mover_candidatura(empresa, davi)
    assert joao.etapa is E.APROVADA
    # Vaga 1, o João, salário, vínculo CLT, admissão hoje.
    digitar("1", "1", "6500", "1", "")
    menu_recrutamento.contratar(empresa, davi)
    assert vaga.status is StatusVaga.PREENCHIDA
    assert "ficou com a vaga 1" in capsys.readouterr().out
    assert empresa.buscar_por_cpf("418.273.650-80").nome == \
        "João Pedro Alves"


def test_reprovar_pede_o_motivo(digitar, empresa, davi):
    marina = empresa.buscar_vaga(1).candidaturas()[1]
    # Vaga 1, Marina (2ª em andamento), Reprovada (2ª opção), motivo.
    digitar("1", "2", "2", "Perfil mais sênior")
    menu_recrutamento.mover_candidatura(empresa, davi)
    assert marina.etapa is E.REPROVADA


def test_cancelar_vaga(digitar, empresa, davi):
    digitar("3", "Não precisa mais")      # vaga 3
    menu_recrutamento.cancelar_vaga(empresa, davi)
    assert empresa.buscar_vaga(3).status is StatusVaga.CANCELADA


def test_gestora_pede_vaga(digitar, empresa):
    ana = empresa.buscar_por_matricula(4)
    digitar("4", "Fazer o front-end", "n")
    menu_recrutamento.pedir_vaga(empresa, ana)
    assert empresa.vagas()[-1].status is StatusVaga.SOLICITADA


def test_funcionario_ve_candidata_e_desiste(digitar, empresa, capsys):
    bruno = empresa.buscar_por_matricula(3)
    menu_recrutamento.vagas_abertas(empresa)
    assert "Coordenar a equipe de vendas" in capsys.readouterr().out
    digitar("2")                          # a vaga 2, interna
    menu_recrutamento.candidatar(empresa, bruno)
    menu_recrutamento.minhas_candidaturas(empresa, bruno)
    assert "Vaga 2: Coordenador, setor Vendas" in capsys.readouterr().out
    digitar("1", "s")
    menu_recrutamento.desistir(empresa, bruno)
    assert empresa.buscar_vaga(2).candidatura_de(bruno.cpf).etapa is \
        E.DESISTIU


def test_menus_tem_o_recrutamento(digitar, empresa, davi, capsys):
    digitar("0")
    menu_rh.menu_rh(empresa, davi, lambda: None)
    assert "Recrutamento" in capsys.readouterr().out
    textos = [o.texto for o in opcoes_de(
        menu_funcionario.opcoes_do_funcionario(
            empresa.buscar_por_matricula(3), empresa=empresa))]
    assert "Desempenho e vagas" in textos


def test_vagas_do_setor_da_gestora(digitar, empresa, capsys):
    digitar("1")
    menu_recrutamento.vagas_do_setor(empresa,
                                     empresa.buscar_por_matricula(4))
    saida = capsys.readouterr().out
    assert "Coordenador" not in saida.split("---")[0]
    assert "João Pedro Alves" in saida


def test_contratar_sem_aprovados(digitar, empresa, davi, capsys):
    digitar("1")
    menu_recrutamento.contratar(empresa, davi)
    assert "Não há nada" in capsys.readouterr().out
