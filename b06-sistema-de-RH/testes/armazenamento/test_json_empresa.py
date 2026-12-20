import json
from datetime import date, timedelta
from decimal import Decimal

import pytest

from interface.exemplo import empresa_de_exemplo
from rh.armazenamento.json_empresa import (carregar, empresa_de_dict,
                                           empresa_para_dict, salvar)
from rh.excecoes import ArquivoInvalido
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VinculoCLT, VinculoPJ
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor
from rh.ponto.afastamento import TipoAfastamento
from rh.recrutamento.candidatura import EtapaSeletiva
from rh.recrutamento.vaga import StatusVaga


@pytest.fixture
def empresa():
    empresa = empresa_de_exemplo(completa=False)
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


def test_ferias_voltam_com_status_e_decisao(empresa, copia):
    # No exemplo, a Fernanda (6) tem férias futuras aprovadas pela Carla
    # (1), as últimas da lista, e o Elias (5) tem um pedido pendente.
    original = empresa.buscar_por_matricula(6).solicitacoes_ferias()[-1]
    pedido = copia.buscar_por_matricula(6).solicitacoes_ferias()[-1]
    assert str(pedido) == str(original)
    assert pedido.decidido_por == 1
    assert pedido.decidido_em == original.decidido_em
    assert pedido.periodo.inicio == original.periodo.inicio
    elias = copia.buscar_por_matricula(5)
    assert elias.saldo_ferias() == \
        empresa.buscar_por_matricula(5).saldo_ferias()
    assert copia.buscar_por_matricula(4).ferias_pendentes()[0][0] is elias


def test_ferias_recusadas_guardam_o_motivo(empresa, tmp_path):
    ana = empresa.buscar_por_matricula(4)
    elias = empresa.buscar_por_matricula(5)
    [(_, pedido)] = ana.ferias_pendentes()
    ana.recusar_ferias(elias, pedido, "Entrega do projeto")
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    volta = carregar(arquivo).buscar_por_matricula(5) \
        .solicitacoes_ferias()[-1]
    assert volta.motivo_recusa == "Entrega do projeto"


def test_ponto_volta_igual(empresa, copia):
    for matricula in (3, 5, 8):
        original = empresa.buscar_por_matricula(matricula)
        carregado = copia.buscar_por_matricula(matricula)
        assert carregado.registros_ponto() == original.registros_ponto()
        assert carregado._ponto.inicio == original._ponto.inicio
        assert carregado.saldo_banco_de_horas() == \
            original.saldo_banco_de_horas()
    elias = copia.buscar_por_matricula(5)
    assert list(elias._ponto.justificativas().values()) == [
        "Consulta médica com declaração"]
    assert elias.faltas() == []


def test_atestado_e_afastamento_voltam_ligados(empresa, tmp_path):
    davi = empresa.buscar_por_matricula(2)
    helena = empresa.buscar_por_matricula(8)
    [(_, atestado)] = davi.atestados_pendentes()
    davi.validar_atestado(helena, atestado)
    # Uma licença daqui a mais de um ano, longe do atestado do exemplo
    # (que é de algumas semanas atrás), seja qual for o dia de hoje.
    longe = date.today() + timedelta(days=400)
    davi.registrar_afastamento(helena, TipoAfastamento.OUTRO, longe,
                               longe + timedelta(days=2))
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    volta = carregar(arquivo).buscar_por_matricula(8)
    [atestado_lido] = volta.atestados()
    com_atestado, sem_atestado = volta.afastamentos()
    # O afastamento aponta para o MESMO objeto da lista de atestados.
    assert com_atestado.atestado is atestado_lido
    assert atestado_lido.decidido_por == 2
    assert sem_atestado.atestado is None
    assert volta.faltas() == []


def test_atestado_pendente_volta_pendente(copia):
    [(helena, atestado)] = copia.buscar_por_matricula(2) \
        .atestados_pendentes()
    assert helena.nome == "Helena Rocha"
    assert atestado.arquivo == "atestado_helena.pdf"


def test_vinculo_volta(copia):
    # No exemplo, o Elias (5) é PJ; os outros, CLT.
    assert copia.buscar_por_matricula(5).vinculo == VinculoPJ()
    assert copia.buscar_por_matricula(3).vinculo == VinculoCLT()


def test_folha_e_holerites_voltam_iguais(empresa, copia):
    # O exemplo tem a folha do mês passado, já paga (e, de novembro em
    # diante, a 1ª parcela do 13º).
    assert len(copia.folhas()) == len(empresa.folhas())
    for original, lida in zip(empresa.folhas(), copia.folhas()):
        assert (lida.competencia, lida.tipo, lida.tabela_ano) == (
            original.competencia, original.tipo, original.tabela_ano)
        assert (lida.status, lida.gerada_por, lida.aprovada_por,
                lida.paga_por) == (original.status, 2, 1, 2)
        for antes, depois in zip(original.holerites(), lida.holerites()):
            assert depois.itens() == antes.itens()
            assert (depois.nome, depois.setor, depois.vinculo,
                    depois.tipo) == (antes.nome, antes.setor,
                                     antes.vinculo, antes.tipo)


def test_holerite_e_uma_fotografia(empresa, tmp_path):
    # Mudar o salário depois não muda o holerite gravado.
    davi = empresa.buscar_por_matricula(2)
    bruno = empresa.buscar_por_matricula(3)
    [folha] = empresa.folhas(TipoFolha.MENSAL)
    antes = folha.holerite_de(3).total_proventos()
    davi.reajustar_salario(bruno, Decimal("4500"))
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    [lida] = carregar(arquivo).folhas(TipoFolha.MENSAL)
    assert lida.holerite_de(3).total_proventos() == antes


def test_dependentes_voltam(copia):
    assert copia.buscar_por_matricula(8).dependentes_ir == 1


def test_beneficios_voltam(empresa, copia):
    for matricula in (3, 6, 8):
        antes = empresa.buscar_por_matricula(matricula).beneficios()
        depois = copia.buscar_por_matricula(matricula).beneficios()
        assert [b.para_dict() for b in depois] == \
            [b.para_dict() for b in antes]


def test_pedido_de_reajuste_volta_e_pode_ser_aprovado(copia):
    [pedido] = copia.reajustes_pendentes()
    assert (pedido.nome, pedido.novo_salario) == ("Helena Rocha",
                                                  Decimal("5000"))
    copia.buscar_por_matricula(1).aprovar_reajuste(pedido)
    assert copia.buscar_por_matricula(8).salario == Decimal("5000")


def test_reajuste_recusado_volta_com_o_motivo(empresa, tmp_path):
    [pedido] = empresa.reajustes_pendentes()
    empresa.buscar_por_matricula(1).recusar_reajuste(pedido, "Sem verba")
    arquivo = tmp_path / "empresa.json"
    salvar(empresa, arquivo)
    [lido] = carregar(arquivo).reajustes()
    assert lido.motivo_recusa == "Sem verba"
    assert lido.decidido_por == 1


def test_desempenho_volta(empresa, copia):
    for matricula in (3, 4, 5, 8):
        antes = empresa.buscar_por_matricula(matricula)
        depois = copia.buscar_por_matricula(matricula)
        assert depois.avaliacoes() == antes.avaliacoes()
        assert depois.treinamentos() == antes.treinamentos()
        assert [(str(m), m.criada_em, m.definida_por, m.concluida_em,
                 m.concluida_por) for m in depois.metas()] == \
            [(str(m), m.criada_em, m.definida_por, m.concluida_em,
              m.concluida_por) for m in antes.metas()]


def test_meta_volta_e_pode_ser_concluida(copia):
    ana, elias = copia.buscar_por_matricula(4), copia.buscar_por_matricula(5)
    [meta] = elias.metas_em_andamento()
    ana.concluir_meta(elias, meta, True)
    assert meta.status.name == "ATINGIDA"


def test_vagas_e_candidatos_voltam(empresa, copia):
    assert [c.nome for c in copia.candidatos()] == \
        [c.nome for c in empresa.candidatos()]
    for antes, depois in zip(empresa.vagas(), copia.vagas()):
        assert str(depois) == str(antes)
        assert depois.descricao == antes.descricao
        assert [c.historico() for c in depois.candidaturas()] == \
            [c.historico() for c in antes.candidaturas()]


def test_candidatura_interna_volta_ligada_ao_funcionario(copia):
    fernanda = copia.buscar_por_matricula(6)
    [c] = copia.buscar_vaga(2).candidaturas()
    assert c.candidato is fernanda and c.interna


def test_selecao_continua_depois_de_carregar(copia):
    davi = copia.buscar_por_matricula(2)
    vaga = copia.buscar_vaga(1)
    joao = vaga.candidaturas()[0]
    davi.mover_candidatura(joao, EtapaSeletiva.APROVADA)
    novo = davi.contratar(joao, Decimal("6000"))
    assert novo.nome == "João Pedro Alves"
    assert vaga.status is StatusVaga.PREENCHIDA


def test_le_arquivo_da_versao_11(empresa):
    # A versão 11 não tinha tipo de folha, ano das tabelas, horas
    # pagas nem avisos lidos: as folhas eram todas mensais.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 11
    dados["folhas"] = [f for f in dados["folhas"] if f["tipo"] == "MENSAL"]
    for folha in dados["folhas"]:
        del folha["tipo"], folha["tabela_ano"]
    for funcionario in dados["funcionarios"]:
        del funcionario["horas_pagas"], funcionario["avisos_lidos"]
    velha = empresa_de_dict(dados)
    [folha] = velha.folhas()
    assert folha.tipo is TipoFolha.MENSAL and not folha.provisoria
    assert velha.buscar_por_matricula(8).horas_pagas() == []


def test_le_arquivo_da_versao_10(empresa):
    # A versão 10 não tinha vagas nem candidatos.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 10
    del dados["vagas"], dados["candidatos"]
    velha = empresa_de_dict(dados)
    assert velha.vagas() == [] and velha.candidatos() == []


def test_le_arquivo_da_versao_9(empresa):
    # A versão 9 não tinha avaliações, metas nem treinamentos.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 9
    for funcionario in dados["funcionarios"]:
        for campo in ("avaliacoes", "metas", "treinamentos"):
            del funcionario[campo]
    elias = empresa_de_dict(dados).buscar_por_matricula(5)
    assert elias.avaliacoes() == [] and elias.metas() == []
    assert elias.treinamentos() == []


def test_le_arquivo_da_versao_8(empresa):
    # A versão 8 não tinha benefícios nem pedidos de reajuste.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 8
    del dados["reajustes"]
    for funcionario in dados["funcionarios"]:
        del funcionario["beneficios"]
    velha = empresa_de_dict(dados)
    assert velha.reajustes() == []
    assert velha.buscar_por_matricula(3).beneficios() == []


def test_le_arquivo_da_versao_7(empresa):
    # A versão 7 não tinha dependentes nem folhas.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 7
    del dados["folhas"]
    for funcionario in dados["funcionarios"]:
        del funcionario["dependentes_ir"]
    velha = empresa_de_dict(dados)
    assert velha.folhas() == []
    assert velha.buscar_por_matricula(8).dependentes_ir == 0


def test_le_arquivo_da_versao_6(empresa):
    # A versão 6 não tinha vínculo: todos voltam como CLT.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 6
    for funcionario in dados["funcionarios"]:
        del funcionario["vinculo"]
    elias = empresa_de_dict(dados).buscar_por_matricula(5)
    assert elias.vinculo == VinculoCLT()


def test_le_arquivo_da_versao_5(empresa):
    # A versão 5 não tinha atestados nem afastamentos.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 5
    for funcionario in dados["funcionarios"]:
        del funcionario["atestados"], funcionario["afastamentos"]
    helena = empresa_de_dict(dados).buscar_por_matricula(8)
    assert helena.atestados() == [] and helena.afastamentos() == []


def test_le_arquivo_da_versao_4(empresa):
    # A versão 4 não tinha ponto: o controle começa no dia da leitura.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 4
    for funcionario in dados["funcionarios"]:
        del funcionario["ponto"]
    bruno = empresa_de_dict(dados).buscar_por_matricula(3)
    assert bruno.registros_ponto() == []
    assert bruno.faltas() == []


def test_le_arquivo_da_versao_3(empresa):
    # A versão 3 não tinha férias.
    dados = empresa_para_dict(empresa)
    dados["versao"] = 3
    for funcionario in dados["funcionarios"]:
        del funcionario["ferias"]
    velha = empresa_de_dict(dados)
    assert velha.buscar_por_matricula(5).solicitacoes_ferias() == []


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
    lambda d: d["funcionarios"][4]["ferias"][0].update(periodo="1999-01-01"),
    lambda d: d["funcionarios"][4]["ferias"][0].update(status="TALVEZ"),
    lambda d: d["funcionarios"][2]["ponto"]["registros"][0].update(
        tipo="PAUSA"),
    lambda d: d["funcionarios"][0].update(vinculo="FREELA"),
    lambda d: d["folhas"][0].update(competencia="13/2026"),
    lambda d: d["folhas"][0]["holerites"][0]["itens"][0].update(
        valor="-10"),
    lambda d: d["funcionarios"][2]["beneficios"][0].update(tipo="BONUS"),
    lambda d: d["funcionarios"][2]["beneficios"][0].update(dias=40),
    lambda d: d["reajustes"][0].update(matricula=99),
    lambda d: d["reajustes"][0].update(novo_salario="muito"),
    lambda d: d["funcionarios"][4]["avaliacoes"][0].update(nota=7),
    lambda d: d["funcionarios"][2]["avaliacoes"][0].update(comentario=""),
    lambda d: d["funcionarios"][4]["metas"][0].update(status="TALVEZ"),
    lambda d: d["funcionarios"][7]["treinamentos"][0].update(
        carga_horaria=0),
    lambda d: d["vagas"][0].update(status="TALVEZ"),
    lambda d: d["vagas"][0].update(setor="Marketing"),
    lambda d: d["vagas"][0]["candidaturas"][0].update(cpf="111.444.777-35"),
    lambda d: d["vagas"][0]["candidaturas"][0].update(historico=[]),
    lambda d: d["vagas"][1]["candidaturas"][0].update(matricula=99),
    lambda d: d["candidatos"][0].update(email=None, telefone=None),
    lambda d: d["folhas"][0].update(tipo="QUINZENAL"),
    lambda d: d["funcionarios"][7]["horas_pagas"][0].update(
        competencia="13/2026"),
])
def test_dados_estragados_viram_arquivo_invalido(empresa, estragar):
    dados = empresa_para_dict(empresa)
    estragar(dados)
    with pytest.raises(ArquivoInvalido):
        empresa_de_dict(dados)
