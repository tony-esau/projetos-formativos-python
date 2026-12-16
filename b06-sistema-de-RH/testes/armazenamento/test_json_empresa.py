import json
from datetime import date
from decimal import Decimal

import pytest

from interface.exemplo import empresa_de_exemplo
from rh.armazenamento.json_empresa import (carregar, empresa_de_dict,
                                           empresa_para_dict, salvar)
from rh.excecoes import ArquivoInvalido
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor


@pytest.fixture
def empresa():
    empresa = empresa_de_exemplo()
    empresa.buscar_por_matricula(3).definir_senha("segredo1")
    return empresa


@pytest.fixture
def copia(empresa, tmp_path):
    """A empresa depois de ir para o arquivo e voltar."""

    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    return carregar(arquivo)


def test_ida_e_volta_nao_perde_nada(empresa, copia):
    assert empresa_para_dict(copia) == empresa_para_dict(empresa)


def test_cada_um_volta_com_a_sua_classe(copia):
    assert type(copia.buscar_por_matricula(1)) is GerenteRH
    assert type(copia.buscar_por_matricula(2)) is AnalistaRH
    assert type(copia.buscar_por_matricula(4)) is Gestor


def test_o_rh_volta_ligado_a_empresa_nova(copia):
    davi = copia.buscar_por_matricula(2)
    bruno = copia.buscar_por_matricula(3)
    davi.reajustar_salario(bruno, Decimal("4200"))
    assert bruno.salario == Decimal("4200")


def test_gestor_volta_gerenciando_o_setor(copia):
    ana = copia.buscar_por_matricula(4)
    assert copia.buscar_setor("TI").gestor is ana
    assert [f.nome for f in ana.consultar_equipe()] == [
        "Elias Nunes", "Helena Rocha"]


def test_desligado_volta_desligado_e_fora_do_setor(copia):
    gustavo = copia.buscar_por_matricula(7)
    assert not gustavo.ativo
    assert gustavo.data_desligamento == date(2026, 6, 30)
    assert gustavo not in copia.buscar_setor("Vendas")


def test_historico_e_senha_voltam(copia):
    bruno = copia.buscar_por_matricula(3)
    assert bruno.confere_senha("segredo1")
    assert len(copia.buscar_por_matricula(7).historico()) == 3


def test_desligado_com_salario_fora_da_faixa_nova(empresa, tmp_path):
    # Depois que o Gustavo saiu, a faixa de Vendedor subiu. Ele precisa
    # continuar carregando com o salário que tinha.
    carla = empresa.buscar_por_matricula(1)
    carla.definir_faixa_salarial(empresa.buscar_cargo("Vendedor"),
                                 Decimal("2500"), Decimal("4000"))
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    gustavo = carregar(arquivo).buscar_por_matricula(7)
    assert gustavo.salario == Decimal("2450")


def test_readmitido_com_o_mesmo_cpf(empresa, tmp_path):
    davi = empresa.buscar_por_matricula(2)
    gustavo = empresa.buscar_por_matricula(7)
    davi.admitir("Gustavo Prado", gustavo.cpf,
                 empresa.buscar_cargo("Vendedor"),
                 empresa.buscar_setor("Vendas"), Decimal("2600"))
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    copia = carregar(arquivo)
    assert copia.buscar_por_cpf(gustavo.cpf).matricula == 9


def test_salvar_guarda_a_versao_anterior(empresa, tmp_path):
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    salvar(empresa, arquivo)
    assert (tmp_path / "empresa.bak").exists()
    assert not (tmp_path / "empresa.tmp").exists()


def test_arquivo_tem_acentos_legiveis_e_dinheiro_em_texto(empresa,
                                                         tmp_path):
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    texto = arquivo.read_text(encoding="utf-8")
    assert "Admissão" in texto
    dados = json.loads(texto)
    assert dados["cargos"][0]["salario_minimo"] == "3000"


def test_json_quebrado(tmp_path):
    arquivo = tmp_path / "empresa.json"
    arquivo.write_text("{ isto não é json", encoding="utf-8")
    with pytest.raises(ArquivoInvalido):
        carregar(arquivo)


def test_horario_dos_eventos_volta_igual(empresa, copia):
    original = empresa.buscar_por_matricula(3).historico()[0]
    carregado = copia.buscar_por_matricula(3).historico()[0]
    assert carregado.registrado_em == original.registrado_em
    assert carregado.registrado_em.tzinfo is not None


def test_autor_e_registro_da_empresa_voltam(empresa, copia):
    original = empresa.buscar_por_matricula(5).historico()[0]
    carregado = copia.buscar_por_matricula(5).historico()[0]
    assert carregado.registrado_por == original.registrado_por == 2
    assert copia.registro() == empresa.registro()
    assert len(copia.registro()) > 0


def test_le_arquivo_da_versao_2(empresa):
    # A versão 2 não tinha o autor nem o registro da empresa.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 2
    del dados["registro"]
    for funcionario in dados["funcionarios"]:
        for evento in funcionario["historico"]:
            del evento["registrado_por"]
    velha = empresa_de_dict(dados)
    assert velha.registro() == []
    assert velha.buscar_por_matricula(5).historico()[0].registrado_por \
        is None


def test_le_arquivo_da_versao_1(empresa):
    # A versão 1 não tinha o horário: o evento volta sem ele.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 1
    for funcionario in dados["funcionarios"]:
        for evento in funcionario["historico"]:
            del evento["registrado_em"]
    bruno = empresa_de_dict(dados).buscar_por_matricula(3)
    assert bruno.historico()[0].registrado_em is None


def test_versao_desconhecida(empresa):
    dados = empresa_para_dict(empresa)
    dados["versao"] = 99
    with pytest.raises(ArquivoInvalido):
        empresa_de_dict(dados)


@pytest.mark.parametrize("estragar", [
    lambda d: d.pop("cargos"),
    lambda d: d["funcionarios"][0].pop("cpf"),
    lambda d: d["funcionarios"][0].update(classe="Diretor"),
    lambda d: d["funcionarios"][0].update(setor="Marketing"),
    lambda d: d["funcionarios"][0].update(data_admissao="ontem"),
    lambda d: d["funcionarios"][1].update(matricula=1),
])
def test_dados_estragados_viram_arquivo_invalido(empresa, estragar):
    dados = empresa_para_dict(empresa)
    estragar(dados)
    with pytest.raises(ArquivoInvalido):
        empresa_de_dict(dados)