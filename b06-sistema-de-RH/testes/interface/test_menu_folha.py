from decimal import Decimal

from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.vinculo import VinculoEstagio, VinculoPJ

from interface import menu_folha, menu_rh
from interface.exemplo import empresa_de_exemplo


def test_itens_do_mes_dependem_do_vinculo():
    empresa = empresa_de_exemplo()
    tabelas = TabelasFiscais.do_ano(2026)
    bruno, elias = (empresa.buscar_por_matricula(m) for m in (3, 5))
    assert [i.descricao for i in menu_folha.itens_do_mes(bruno, tabelas)] \
        == ["Salário", "INSS", "Vale-transporte"]
    assert [i.descricao for i in menu_folha.itens_do_mes(elias, tabelas)] \
        == ["Valor do contrato"]


def test_simular_mostra_o_liquido(capsys):
    carla = empresa_de_exemplo().buscar_por_matricula(1)
    menu_folha.simular_liquido(carla, 2026)
    saida = capsys.readouterr().out
    assert "Líquido:" in saida
    assert "- R$ " in saida and "IRRF" in saida


def test_alterar_vinculo_pela_tela(digitar):
    empresa = empresa_de_exemplo()
    davi, helena = (empresa.buscar_por_matricula(m) for m in (2, 8))
    opcao = [c().tipo() for c in menu_folha.VINCULOS.values()] \
        .index("Estágio") + 1
    digitar("8", str(opcao))
    menu_rh.alterar_vinculo(empresa, davi)
    assert helena.vinculo == VinculoEstagio()
    assert helena.salario == Decimal("4500")


def test_escolher_vinculo_cancelado(digitar):
    digitar("0")
    assert menu_folha.escolher_vinculo() is None
    digitar("3")
    assert menu_folha.escolher_vinculo() == VinculoPJ()


# ---------------- holerites e folhas ----------------
def test_meus_holerites(digitar, capsys):
    empresa = empresa_de_exemplo()
    helena = empresa.buscar_por_matricula(8)
    digitar("1")
    menu_folha.meus_holerites(empresa, helena)
    saida = capsys.readouterr().out
    assert "Holerite de" in saida and "Helena Rocha" in saida


def test_gerar_folha_pela_tela(digitar, capsys):
    empresa = empresa_de_exemplo()
    davi = empresa.buscar_por_matricula(2)
    digitar("")                  # o mês atual
    menu_folha.gerar_folha(davi)
    [_, atual] = empresa.folhas()
    assert atual.status.name == "RASCUNHO"
    assert "Rascunho" in capsys.readouterr().out


def test_aprovar_e_pagar_pela_tela(digitar):
    empresa = empresa_de_exemplo()
    davi, carla = (empresa.buscar_por_matricula(m) for m in (2, 1))
    digitar("")
    menu_folha.gerar_folha(davi)
    digitar("1", "s")            # a única folha em rascunho
    menu_folha.aprovar_folha(empresa, carla)
    digitar("1", "s")            # a única folha aprovada (não paga)
    menu_folha.marcar_como_paga(empresa, davi)
    assert [f.status.name for f in empresa.folhas()] == ["PAGA", "PAGA"]


def test_ver_folha_e_um_holerite(digitar, capsys):
    empresa = empresa_de_exemplo()
    digitar("1", "3")            # a folha do mês passado e o Bruno
    menu_folha.ver_folha(empresa)
    saida = capsys.readouterr().out
    assert "Total bruto" in saida
    assert "Bruno Reis · matrícula 3" in saida


def test_definir_dependentes_pela_tela(digitar):
    empresa = empresa_de_exemplo()
    davi, bruno = (empresa.buscar_por_matricula(m) for m in (2, 3))
    digitar("3", "2")
    menu_rh.definir_dependentes(empresa, davi)
    assert bruno.dependentes_ir == 2
