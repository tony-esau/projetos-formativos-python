from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor

from interface.exemplo import empresa_de_exemplo


def test_empresa_de_exemplo():
    empresa = empresa_de_exemplo()
    assert len(empresa.funcionarios()) == 8
    assert len(empresa) == 7
    assert isinstance(empresa.buscar_por_matricula(1), GerenteRH)
    ana = empresa.buscar_por_matricula(4)
    assert isinstance(ana, Gestor)
    assert empresa.buscar_setor("TI").gestor is ana


def test_cada_chamada_cria_uma_empresa_nova():
    assert empresa_de_exemplo() is not empresa_de_exemplo()
