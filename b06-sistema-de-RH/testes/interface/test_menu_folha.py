from datetime import date
from decimal import Decimal

import pytest

from rh.folha.competencia import Competencia
from rh.folha.tabelas_fiscais import TabelasFiscais
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VinculoEstagio, VinculoPJ

from interface import menu_folha, menu_rh
from interface.exemplo import empresa_de_exemplo


def test_itens_do_mes_dependem_do_vinculo():
    empresa = empresa_de_exemplo(completa=False)
    tabelas = TabelasFiscais.do_ano(2026)
    bruno, elias = (empresa.buscar_por_matricula(m) for m in (3, 5))
    assert [i.descricao for i in menu_folha.itens_do_mes(bruno, tabelas)] \
        == ["Salário", "INSS", "Vale-transporte", "FGTS (8%)"]
    assert [i.descricao for i in menu_folha.itens_do_mes(elias, tabelas)] \
        == ["Valor do contrato"]


def test_simular_sem_a_tabela_do_ano_usa_a_anterior(capsys):
    carla = empresa_de_exemplo(completa=False).buscar_por_matricula(1)
    menu_folha.simular_liquido(carla, 2099)
    saida = capsys.readouterr().out
    assert "ainda não saíram" in saida and "as de 2026" in saida


def test_simular_mostra_o_liquido(capsys):
    carla = empresa_de_exemplo(completa=False).buscar_por_matricula(1)
    menu_folha.simular_liquido(carla, 2026)
    saida = capsys.readouterr().out
    assert "Líquido a receber" in saida
    assert "Descontos" in saida and "IRRF" in saida


def test_alterar_vinculo_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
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
    empresa = empresa_de_exemplo(completa=False)
    helena = empresa.buscar_por_matricula(8)
    digitar("1", "n")            # o holerite, sem PDF
    menu_folha.meus_holerites(empresa, helena)
    saida = capsys.readouterr().out
    assert "Holerite de" in saida and "Helena Rocha" in saida


def test_gerar_folha_pela_tela(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    davi = empresa.buscar_por_matricula(2)
    # Outubro de 2026: tem tabela e o exemplo nunca gera essa folha.
    digitar("10/2026")
    menu_folha.gerar_folha(davi)
    outubro = empresa.folha_de(Competencia(2026, 10))
    assert outubro.status.name == "RASCUNHO"
    assert "rascunho" in capsys.readouterr().out


def test_aprovar_e_pagar_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    davi, carla = (empresa.buscar_por_matricula(m) for m in (2, 1))
    digitar("10/2026")
    menu_folha.gerar_folha(davi)
    digitar("1", "s")            # a única folha em rascunho
    menu_folha.aprovar_folha(empresa, carla)
    digitar("1", "s")            # a única folha aprovada (não paga)
    menu_folha.marcar_como_paga(empresa, davi)
    assert {f.status.name for f in empresa.folhas()} == {"PAGA"}


def test_ver_folha_e_um_holerite(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    digitar("1", "3", "n")       # a folha do mês passado, o Bruno, sem PDF
    menu_folha.ver_folha(empresa)
    saida = capsys.readouterr().out
    assert "Total bruto" in saida
    assert "Bruno Reis, matrícula 3" in saida


def test_definir_dependentes_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    davi, bruno = (empresa.buscar_por_matricula(m) for m in (2, 3))
    digitar("3", "2")
    menu_rh.definir_dependentes(empresa, davi)
    assert bruno.dependentes_ir == 2


def test_holerite_mostra_o_fgts_fora_do_liquido(capsys):
    empresa = empresa_de_exemplo(completa=False)
    [folha] = empresa.folhas(TipoFolha.MENSAL)
    menu_folha.mostrar_holerite(folha.holerite_de(3))
    saida = capsys.readouterr().out
    assert "FGTS (8%)" in saida and "fora do líquido" in saida


def test_ano_sem_tabela_oferece_rascunho_provisorio(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    davi = empresa.buscar_por_matricula(2)
    tentativas = []

    def gerar(provisoria):
        """Falha sem a tabela; com provisoria=True, gera de verdade."""

        tentativas.append(provisoria)
        if not provisoria:
            from rh.excecoes import TabelaFiscalNaoEncontrada
            raise TabelaFiscalNaoEncontrada("Não há tabelas de 2099")
        return davi.gerar_folha(Competencia.de_data(date.today()),
                                provisoria=True)

    digitar("s")
    menu_folha.gerar_com_tabelas(gerar, 2099)
    assert tentativas == [False, True]
    assert "não poderá ser aprovado" in capsys.readouterr().out
    digitar("n")
    tentativas.clear()
    menu_folha.gerar_com_tabelas(gerar, 2099)
    assert tentativas == [False]


def test_gerar_13o_pela_tela(digitar):
    empresa = empresa_de_exemplo(completa=False)
    davi = empresa.buscar_por_matricula(2)
    ano = empresa.folhas(TipoFolha.MENSAL)[0].competencia.ano
    if empresa.folha_de(Competencia(ano, 11),
                        TipoFolha.DECIMO_TERCEIRO_1) is None:
        pytest.skip("O exemplo só tem a 1ª parcela de novembro em diante.")
    digitar(str(ano), "2")
    menu_folha.gerar_decimo_terceiro(davi, empresa)
    assert empresa.folha_de(Competencia(ano, 12),
                            TipoFolha.DECIMO_TERCEIRO_2) is not None


def test_pagar_horas_extras_pela_tela(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    davi = empresa.buscar_por_matricula(2)
    helena = empresa.buscar_por_matricula(8)
    # Meia hora: o banco da Helena no exemplo sempre tem pelo menos
    # isso, seja qual for o dia de hoje.
    digitar("8", "00:30", "")
    menu_rh.pagar_horas_extras(empresa, davi)
    assert "Horas extras 50% (0h30)" in capsys.readouterr().out
    assert len(helena.horas_pagas()) == 2
