from interface import tela
from interface.estilo import ajustar, pintar, visivel


def test_tabela_com_moldura_e_numeros_a_direita(capsys):
    tela.tabela([("Nome", 6), ("Setor", 6), ("Salário", 12)],
                [["Ana", "TI", "R$ 4.000,00"],
                 ["Fernanda", "Vendas", "R$ 2.600,00"]])
    linhas = capsys.readouterr().out.splitlines()
    assert linhas[0] == "  ┌────────┬────────┬──────────┐"
    assert linhas[1] == "  │ Nome   │ Setor  │  Salário │"
    assert linhas[3] == "  │ Ana    │ TI     │ 4.000,00 │"
    # Nome longo demais termina em reticências; o número nunca é cortado.
    assert linhas[4] == "  │ Ferna… │ Vendas │ 2.600,00 │"
    assert linhas[-1] == "  Valores em reais (R$)."


def test_linha_de_total_em_destaque(capsys):
    tela.tabela([("Setor", 10), ("Pessoas", 7)],
                [["TI", "3"], ["RH", "2"], ["Total", "5"]])
    linhas = capsys.readouterr().out.splitlines()
    # Um traço separa a linha de total das outras.
    assert linhas[5].startswith("  ├") and "Total" in linhas[6]


def test_tabela_vazia(capsys):
    tela.tabela([("Nome", 6)], [])
    assert "(nada para mostrar)" in capsys.readouterr().out


def test_tabela_estreita_corta_o_texto_e_nao_o_numero(monkeypatch,
                                                      capsys):
    monkeypatch.setenv("COLUMNS", "66")
    tela.tabela([("Descrição longa", 50), ("Valor", 12)],
                [["x" * 50, "R$ 123.456,78"]])
    saida = capsys.readouterr().out
    assert "123.456,78" in saida
    assert all(visivel(linha) <= tela.largura()
               for linha in saida.splitlines())


def test_texto_longo_quebra_com_margem(capsys):
    tela.texto("palavra " * 30)
    linhas = capsys.readouterr().out.splitlines()
    assert len(linhas) > 1
    assert all(linha.startswith("  ") for linha in linhas)


def test_mensagens_com_simbolos(capsys):
    tela.sucesso("Feito")
    tela.erro("Deu errado")
    tela.aviso("Cuidado")
    saida = capsys.readouterr().out
    assert "✓ Feito" in saida and "✗ Deu errado" in saida
    assert "! Cuidado" in saida


def test_sem_terminal_nao_ha_cores():
    # Nos testes, a saída não é um terminal: nada de códigos de cor.
    assert pintar("oi", "negrito", "verde") == "oi"


def test_ajustar():
    assert ajustar("abc", 5) == "abc  "
    assert ajustar("abc", 5, ">") == "  abc"
    assert ajustar("abcdef", 4) == "abc…"


def test_tela_inicial_e_caixa(capsys):
    tela.tela_inicial(("Cariri Tecnologia",))
    saida = capsys.readouterr().out
    assert "SISTEMA DE RH" in saida and "Cariri Tecnologia" in saida
    assert "█" in saida
