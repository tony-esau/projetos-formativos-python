from interface.app import abrir_empresa, entrar
from interface.exemplo import empresa_de_exemplo
from rh.armazenamento.json_empresa import carregar


def test_primeiro_acesso_cria_a_senha(digitar):
    empresa = empresa_de_exemplo(completa=False)
    salvou = []
    # matrícula, senha nova, repetição, Enter da pausa
    digitar("2", "segredo1", "segredo1", "")
    davi = entrar(empresa, lambda: salvou.append(True))
    assert davi is empresa.buscar_por_matricula(2)
    assert davi.confere_senha("segredo1")
    assert salvou == [True]


def test_entrar_com_senha(digitar):
    empresa = empresa_de_exemplo(completa=False)
    empresa.buscar_por_matricula(3).definir_senha("segredo1")
    digitar("3", "errada", "", "3", "segredo1")
    assert entrar(empresa).matricula == 3


def test_senhas_diferentes_no_primeiro_acesso(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    digitar("3", "segredo1", "segredo2", "", "")
    assert entrar(empresa) is None
    assert not empresa.buscar_por_matricula(3).tem_senha
    assert "não são iguais" in capsys.readouterr().out


def test_senha_curta_no_primeiro_acesso(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    digitar("3", "123", "123", "", "")
    assert entrar(empresa) is None
    assert "pelo menos 6" in capsys.readouterr().out


def test_entrar_insiste_ate_achar_alguem_ativo(digitar, capsys):
    empresa = empresa_de_exemplo(completa=False)
    empresa.buscar_por_matricula(3).definir_senha("segredo1")
    # texto, matrícula que não existe, desligado (7), e por fim a 3;
    # cada erro pede um Enter de pausa.
    digitar("abc", "", "99", "", "7", "", "3", "segredo1")
    assert entrar(empresa).matricula == 3
    saida = capsys.readouterr().out
    assert "A matrícula é um número" in saida
    assert "não pode entrar" in saida


def test_enter_vazio_sai(digitar):
    digitar("")
    assert entrar(empresa_de_exemplo(completa=False)) is None


def test_abrir_empresa_cria_e_salva(digitar, tmp_path):
    arquivo = tmp_path / "dados" / "empresa.json"
    digitar("1")                 # empresa de exemplo
    empresa = abrir_empresa(arquivo)
    assert arquivo.exists()
    assert carregar(arquivo).nome == empresa.nome


def test_abrir_empresa_carrega_o_que_existe(digitar, tmp_path):
    arquivo = tmp_path / "empresa.json"
    digitar("1")
    abrir_empresa(arquivo)
    digitar()                    # não pode perguntar mais nada
    assert len(abrir_empresa(arquivo).funcionarios()) == \
        len(empresa_de_exemplo().funcionarios())
