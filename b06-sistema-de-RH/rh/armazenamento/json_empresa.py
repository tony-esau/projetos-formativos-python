"""Salva e carrega uma Empresa inteira num arquivo JSON.

As regras do sistema ficam nas classes; este módulo só traduz objetos
em dicionários (e de volta). O JSON só conhece textos, números, listas,
dicionários, true/false e null. Por isso:
- Decimal vira texto ("4500.00"), para não perder centavos com float;
- date vira texto no formato ISO ("2026-12-16");
- o papel de cada pessoa vira o nome da classe ("Gestor").
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from rh.beneficios.beneficio import beneficio_de_dict
from rh.desempenho.avaliacao import Avaliacao, Nota
from rh.desempenho.meta import Meta, StatusMeta
from rh.desempenho.treinamento import Treinamento
from rh.excecoes import ArquivoInvalido, ErroRH
from rh.ferias.solicitacao_ferias import SolicitacaoFerias
from rh.folha.competencia import Competencia
from rh.folha.folha_pagamento import FolhaDePagamento, StatusFolha
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import ItemHolerite, TipoItem
from rh.folha.reajuste import SolicitacaoReajuste
from rh.folha.rescisao import MotivoRescisao, Rescisao
from rh.folha.tipo_folha import TipoFolha
from rh.folha.vinculo import VINCULOS
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.candidato import Candidato
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor
from rh.ponto.afastamento import Afastamento, TipoAfastamento
from rh.ponto.atestado import Atestado
from rh.ponto.horas_extras import PagamentoDeHoras
from rh.ponto.banco_de_horas import BancoDeHoras
from rh.ponto.registro_ponto import RegistroPonto, TipoRegistro
from rh.recrutamento.candidatura import (Candidatura, EtapaSeletiva,
                                         RegistroEtapa)
from rh.recrutamento.vaga import StatusVaga, Vaga
from rh.solicitacao import StatusSolicitacao

VERSAO = 13
# Arquivos que ainda sabemos ler. Os campos que surgiram depois ficam
# desconhecidos (None ou vazios) ao ler um arquivo mais antigo:
# - versão 1: sem o horário dos eventos;
# - versão 2: sem quem fez cada mudança e sem o registro da empresa;
# - versão 3: sem as férias;
# - versão 4: sem o ponto (o controle começa no dia da leitura);
# - versão 5: sem atestados e afastamentos;
# - versão 6: sem o vínculo (todos eram CLT);
# - versão 7: sem dependentes e sem folhas de pagamento;
# - versão 8: sem benefícios e sem pedidos de reajuste;
# - versão 9: sem avaliações, metas e treinamentos;
# - versão 10: sem vagas e sem candidatos;
# - versão 11: sem avisos lidos, horas pagas e tipo de folha (todas
#   eram mensais, calculadas com as tabelas do próprio ano);
# - versão 12: sem rescisões (os desligados saíram sem o cálculo).
VERSOES_ACEITAS = set(range(1, VERSAO + 1))

# Do nome gravado no arquivo para a classe. Um dicionário assim evita
# uma fila de if/elif e garante que só essas classes são criadas.
CLASSES = {classe.__name__: classe
           for classe in (Funcionario, Gestor, AnalistaRH, GerenteRH)}


# ---------------- objeto → dicionário ----------------
def evento_para_dict(evento: EventoHistorico) -> dict:
    """Um evento do histórico como dicionário."""

    registrado = evento.registrado_em
    return {"data": evento.data.isoformat(), "tipo": evento.tipo.name,
            "descricao": evento.descricao,
            "registrado_em": registrado.isoformat() if registrado else None,
            "registrado_por": evento.registrado_por}


def _data_ou_none(valor: date | datetime | None) -> str | None:
    """Data (ou data e hora) em texto ISO, ou None."""

    return valor.isoformat() if valor else None


def ferias_para_dict(solicitacao: SolicitacaoFerias) -> dict:
    """Um pedido de férias como dicionário."""

    return {"periodo": solicitacao.periodo.inicio.isoformat(),
            "inicio": solicitacao.inicio.isoformat(),
            "dias": solicitacao.dias,
            "data_pedido": solicitacao.data_pedido.isoformat(),
            "status": solicitacao.status.name,
            "motivo_recusa": solicitacao.motivo_recusa,
            "decidido_por": solicitacao.decidido_por,
            "decidido_em": _data_ou_none(solicitacao.decidido_em)}


def ponto_para_dict(ponto: BancoDeHoras) -> dict:
    """O ponto como dicionário. As chaves de um dict em JSON precisam
    ser textos, então os dias das justificativas viram texto ISO.
    """

    return {"inicio": ponto.inicio.isoformat(),
            "registros": [{"quando": r.quando.isoformat(),
                           "tipo": r.tipo.name}
                          for r in ponto.registros()],
            "justificativas": {dia.isoformat(): motivo for dia, motivo
                               in ponto.justificativas().items()}}


def status_para_dict(solicitacao) -> dict:
    """Os campos de status de qualquer Solicitacao (férias, atestado)."""

    return {"status": solicitacao.status.name,
            "motivo_recusa": solicitacao.motivo_recusa,
            "decidido_por": solicitacao.decidido_por,
            "decidido_em": _data_ou_none(solicitacao.decidido_em)}


def atestado_para_dict(atestado: Atestado) -> dict:
    """Um atestado como dicionário."""

    return {"inicio": atestado.inicio.isoformat(), "dias": atestado.dias,
            "arquivo": atestado.arquivo,
            "data_envio": atestado.data_envio.isoformat(),
            **status_para_dict(atestado)}


def afastamento_para_dict(afastamento: Afastamento,
                          atestados: list[Atestado]) -> dict:
    """Um afastamento como dicionário.

    O atestado de origem vira a posição dele na lista de atestados:
    no arquivo, um objeto não pode apontar para outro, então a ligação
    é guardada como um número.
    """

    origem = afastamento.atestado
    return {"tipo": afastamento.tipo.name,
            "inicio": afastamento.inicio.isoformat(),
            "fim": afastamento.fim.isoformat(),
            "atestado": atestados.index(origem) if origem else None,
            "registrado_por": afastamento.registrado_por}


def avaliacao_para_dict(avaliacao: Avaliacao) -> dict:
    """Uma avaliação: a nota vai como número (o value do IntEnum)."""

    return {"data": avaliacao.data.isoformat(),
            "nota": avaliacao.nota.value,
            "avaliador": avaliacao.avaliador,
            "comentario": avaliacao.comentario}


def meta_para_dict(meta: Meta) -> dict:
    """Uma meta, com a situação e quem a concluiu."""

    return {"descricao": meta.descricao, "prazo": meta.prazo.isoformat(),
            "criada_em": meta.criada_em.isoformat(),
            "definida_por": meta.definida_por,
            "status": meta.status.name,
            "concluida_em": (meta.concluida_em.isoformat()
                             if meta.concluida_em else None),
            "concluida_por": meta.concluida_por}


def treinamento_para_dict(treinamento: Treinamento) -> dict:
    """Um treinamento concluído."""

    return {"nome": treinamento.nome,
            "carga_horaria": treinamento.carga_horaria,
            "concluido_em": treinamento.concluido_em.isoformat(),
            "registrado_por": treinamento.registrado_por}


def avaliacao_de_dict(dados: dict) -> Avaliacao:
    """Recria a avaliação, passando pelas mesmas validações."""

    return Avaliacao(date.fromisoformat(dados["data"]), Nota(dados["nota"]),
                     dados["avaliador"], dados["comentario"])


def meta_de_dict(dados: dict) -> Meta:
    """Recria a meta e devolve a situação gravada."""

    meta = Meta(dados["descricao"], date.fromisoformat(dados["prazo"]),
                date.fromisoformat(dados["criada_em"]),
                dados["definida_por"])
    concluida = dados["concluida_em"]
    meta._restaurar(StatusMeta[dados["status"]],
                    date.fromisoformat(concluida) if concluida else None,
                    dados["concluida_por"])
    return meta


def treinamento_de_dict(dados: dict) -> Treinamento:
    """Recria o treinamento."""

    return Treinamento(dados["nome"], dados["carga_horaria"],
                       date.fromisoformat(dados["concluido_em"]),
                       dados["registrado_por"])


def funcionario_para_dict(funcionario: Funcionario) -> dict:
    """Um funcionário, de qualquer papel, como dicionário."""

    dados = {
        "classe": type(funcionario).__name__,
        "matricula": funcionario.matricula,
        "nome": funcionario.nome,
        "cpf": funcionario.cpf,
        "email": funcionario.email,
        "telefone": funcionario.telefone,
        "cargo": funcionario.cargo.nome,
        "setor": funcionario.setor.nome,
        "salario": str(funcionario.salario),
        "vinculo": funcionario.vinculo.CHAVE,
        "dependentes_ir": funcionario.dependentes_ir,
        "beneficios": [b.para_dict() for b in funcionario.beneficios()],
        "data_admissao": funcionario.data_admissao.isoformat(),
        "data_desligamento": (funcionario.data_desligamento.isoformat()
                              if funcionario.data_desligamento else None),
        "senha": funcionario._senha,
        "historico": [evento_para_dict(e) for e in funcionario.historico()],
        "ferias": [ferias_para_dict(s)
                   for s in funcionario.solicitacoes_ferias()],
        "ponto": ponto_para_dict(funcionario._ponto),
        "atestados": [atestado_para_dict(a)
                      for a in funcionario.atestados()],
        "afastamentos": [afastamento_para_dict(a, funcionario.atestados())
                         for a in funcionario.afastamentos()],
        "avaliacoes": [avaliacao_para_dict(a)
                       for a in funcionario.avaliacoes()],
        "metas": [meta_para_dict(m) for m in funcionario.metas()],
        "treinamentos": [treinamento_para_dict(t)
                         for t in funcionario.treinamentos()],
        "avisos_lidos": sorted(funcionario.avisos_lidos()),
        "horas_pagas": [{"competencia": p.competencia.chave(),
                         "minutos": p.minutos,
                         "registrado_em": p.registrado_em.isoformat(),
                         "registrado_por": p.registrado_por}
                        for p in funcionario.horas_pagas()],
    }
    if funcionario.rescisao is not None:
        dados["rescisao"] = rescisao_para_dict(funcionario.rescisao)
    if isinstance(funcionario, Gestor):
        gerido = funcionario.setor_gerido
        dados["setor_gerido"] = gerido.nome if gerido else None
    return dados


def itens_para_lista(itens) -> list[dict]:
    """Os itens de um holerite ou de uma rescisão, como dicionários."""

    return [{"descricao": i.descricao, "tipo": i.tipo.name,
             "valor": str(i.valor)} for i in itens]


def itens_de_lista(lista: list[dict]) -> list[ItemHolerite]:
    """O caminho de volta de itens_para_lista."""

    return [ItemHolerite(linha["descricao"], TipoItem[linha["tipo"]],
                         Decimal(linha["valor"])) for linha in lista]


def rescisao_para_dict(rescisao: Rescisao) -> dict:
    """A rescisão como dicionário. Os valores ficam gravados como foram
    calculados, como num holerite."""

    return {"data": rescisao.data.isoformat(),
            "motivo": rescisao.motivo.name,
            "aviso_indenizado": rescisao.aviso_indenizado,
            "dias_de_aviso": rescisao.dias_de_aviso,
            "saldo_na_rescisao": rescisao.saldo_na_rescisao,
            "tabela_ano": rescisao.tabela_ano,
            "calculada_por": rescisao.calculada_por,
            "momento": _data_ou_none(rescisao.momento),
            "itens": itens_para_lista(rescisao.itens)}


def rescisao_de_dict(dados: dict) -> Rescisao:
    """Recria a rescisão gravada, sem recalcular nada."""

    momento = dados.get("momento")
    return Rescisao(date.fromisoformat(dados["data"]),
                    MotivoRescisao[dados["motivo"]],
                    dados["aviso_indenizado"], dados["dias_de_aviso"],
                    dados["saldo_na_rescisao"],
                    tuple(itens_de_lista(dados["itens"])),
                    dados["tabela_ano"], dados.get("calculada_por"),
                    datetime.fromisoformat(momento) if momento else None)


def holerite_para_dict(holerite: Holerite) -> dict:
    """Um holerite como dicionário, com a fotografia da pessoa."""

    return {"matricula": holerite.matricula, "nome": holerite.nome,
            "cargo": holerite.cargo, "setor": holerite.setor,
            "vinculo": holerite.vinculo,
            "itens": itens_para_lista(holerite.itens())}


def folha_para_dict(folha: FolhaDePagamento) -> dict:
    """Uma folha de pagamento como dicionário."""

    return {"competencia": folha.competencia.chave(),
            "tipo": folha.tipo.name,
            "tabela_ano": folha.tabela_ano,
            "status": folha.status.name,
            "gerada_por": folha.gerada_por,
            "aprovada_por": folha.aprovada_por,
            "paga_por": folha.paga_por,
            "holerites": [holerite_para_dict(h) for h in folha.holerites()]}


def reajuste_para_dict(pedido: SolicitacaoReajuste) -> dict:
    """Um pedido de reajuste como dicionário."""

    return {"matricula": pedido.matricula, "nome": pedido.nome,
            "salario_atual": str(pedido.salario_atual),
            "novo_salario": str(pedido.novo_salario),
            "justificativa": pedido.justificativa,
            "novo_cargo": pedido.novo_cargo.nome if pedido.novo_cargo
            else None,
            "data_pedido": pedido.data_pedido.isoformat(),
            "solicitado_por": pedido.solicitado_por,
            **status_para_dict(pedido)}


def candidato_para_dict(candidato: Candidato) -> dict:
    """Um candidato de fora."""

    return {"nome": candidato.nome, "cpf": candidato.cpf,
            "email": candidato.email, "telefone": candidato.telefone,
            "cadastrado_em": candidato.cadastrado_em.isoformat()}


def candidatura_para_dict(candidatura: Candidatura) -> dict:
    """Uma candidatura: quem é (matrícula ou CPF) e as etapas."""

    pessoa = candidatura.candidato
    return {"matricula": pessoa.matricula if candidatura.interna else None,
            "cpf": None if candidatura.interna else pessoa.cpf,
            "historico": [{"etapa": r.etapa.name,
                           "data": r.data.isoformat(),
                           "observacao": r.observacao, "por": r.por}
                          for r in candidatura.historico()]}


def vaga_para_dict(vaga: Vaga) -> dict:
    """Uma vaga, com as candidaturas dentro."""

    def data(dia: date | None) -> str | None:
        """A data em texto, ou None."""

        return dia.isoformat() if dia else None

    return {"codigo": vaga.codigo, "cargo": vaga.cargo.nome,
            "setor": vaga.setor.nome, "descricao": vaga.descricao,
            "interna": vaga.interna, "criada_em": vaga.criada_em.isoformat(),
            "solicitada_por": vaga.solicitada_por,
            "status": vaga.status.name, "aberta_em": data(vaga.aberta_em),
            "encerrada_em": data(vaga.encerrada_em), "motivo": vaga.motivo,
            "candidaturas": [candidatura_para_dict(c)
                             for c in vaga.candidaturas()]}


def empresa_para_dict(empresa: Empresa) -> dict:
    """A empresa inteira como dicionário, pronto para o json.dump."""

    return {
        "versao": VERSAO,
        "nome": empresa.nome,
        "setores": [{"nome": s.nome} for s in empresa.setores()],
        "cargos": [{"nome": c.nome,
                    "salario_minimo": str(c.salario_minimo),
                    "salario_maximo": str(c.salario_maximo)}
                   for c in empresa.cargos()],
        "funcionarios": [funcionario_para_dict(f)
                         for f in empresa.funcionarios()],
        "registro": [evento_para_dict(e) for e in empresa.registro()],
        "folhas": [folha_para_dict(f) for f in empresa.folhas()],
        "reajustes": [reajuste_para_dict(r) for r in empresa.reajustes()],
        "candidatos": [candidato_para_dict(c) for c in empresa.candidatos()],
        "vagas": [vaga_para_dict(v) for v in empresa.vagas()],
    }


# ---------------- dicionário → objeto ----------------
def evento_de_dict(dados: dict) -> EventoHistorico:
    """Recria um evento do histórico."""

    # get() devolve None se a chave não existe (arquivos da versão 1).
    registrado = dados.get("registrado_em")
    return EventoHistorico(
        date.fromisoformat(dados["data"]), TipoEvento[dados["tipo"]],
        dados["descricao"],
        datetime.fromisoformat(registrado) if registrado else None,
        dados.get("registrado_por"))


def ferias_de_dict(funcionario: Funcionario, dados: dict):
    """Recria um pedido de férias dentro do controle do funcionário."""

    solicitacao = funcionario._ferias._restaurar(
        date.fromisoformat(dados["periodo"]),
        date.fromisoformat(dados["inicio"]), dados["dias"],
        date.fromisoformat(dados["data_pedido"]))
    status_de_dict(solicitacao, dados)


def status_de_dict(solicitacao, dados: dict):
    """Devolve a qualquer Solicitacao o status gravado."""

    decidido_em = dados["decidido_em"]
    solicitacao._restaurar_status(
        StatusSolicitacao[dados["status"]], dados["motivo_recusa"],
        dados["decidido_por"],
        datetime.fromisoformat(decidido_em) if decidido_em else None)


def afastamentos_de_dict(funcionario: Funcionario, dados: dict):
    """Devolve ao funcionário os atestados e os afastamentos gravados."""

    atestados = []
    for item in dados.get("atestados", []):
        atestado = Atestado(date.fromisoformat(item["inicio"]),
                            item["dias"], item["arquivo"],
                            date.fromisoformat(item["data_envio"]))
        status_de_dict(atestado, item)
        atestados.append(atestado)
    afastamentos = []
    for item in dados.get("afastamentos", []):
        origem = item["atestado"]
        afastamentos.append(Afastamento(
            TipoAfastamento[item["tipo"]],
            date.fromisoformat(item["inicio"]),
            date.fromisoformat(item["fim"]),
            atestados[origem] if origem is not None else None,
            item["registrado_por"]))
    funcionario._restaurar_afastamentos(atestados, afastamentos)


def ponto_de_dict(funcionario: Funcionario, dados: dict):
    """Devolve ao funcionário o ponto gravado."""

    funcionario._ponto._restaurar(
        date.fromisoformat(dados["inicio"]),
        [RegistroPonto(datetime.fromisoformat(r["quando"]),
                       TipoRegistro[r["tipo"]])
         for r in dados["registros"]],
        {date.fromisoformat(dia): motivo
         for dia, motivo in dados["justificativas"].items()})


def funcionario_de_dict(empresa: Empresa, dados: dict) -> Funcionario:
    """Recria um funcionário e o cadastra na empresa."""

    classe = CLASSES[dados["classe"]]
    cargo = empresa.buscar_cargo(dados["cargo"])
    argumentos = [dados["nome"], dados["cpf"], dados["matricula"], cargo,
                  empresa.buscar_setor(dados["setor"]),
                  # Provisório: o salário gravado entra no _restaurar,
                  # porque a faixa do cargo pode ter mudado depois que
                  # um funcionário já desligado saiu.
                  cargo.salario_minimo,
                  date.fromisoformat(dados["data_admissao"]),
                  dados["email"], dados["telefone"]]
    # O RH recebe a empresa como primeiro argumento.
    if issubclass(classe, AnalistaRH):
        argumentos.insert(0, empresa)
    # Arquivos até a versão 6 não têm vínculo: todos eram CLT.
    vinculo = VINCULOS[dados.get("vinculo", "CLT")]()
    funcionario = classe(*argumentos, vinculo=vinculo)

    desligamento = dados["data_desligamento"]
    funcionario._restaurar(
        Decimal(dados["salario"]),
        [evento_de_dict(e) for e in dados["historico"]],
        date.fromisoformat(desligamento) if desligamento else None,
        dados["senha"], dados.get("dependentes_ir", 0),
        [beneficio_de_dict(b) for b in dados.get("beneficios", [])],
        [avaliacao_de_dict(a) for a in dados.get("avaliacoes", [])],
        [meta_de_dict(m) for m in dados.get("metas", [])],
        [treinamento_de_dict(t) for t in dados.get("treinamentos", [])],
        [PagamentoDeHoras(Competencia.de_texto(p["competencia"]),
                          p["minutos"],
                          date.fromisoformat(p["registrado_em"]),
                          p["registrado_por"])
         for p in dados.get("horas_pagas", [])])
    funcionario.marcar_como_lidos(set(dados.get("avisos_lidos", [])))
    for pedido in dados.get("ferias", []):
        ferias_de_dict(funcionario, pedido)
    if "ponto" in dados:
        ponto_de_dict(funcionario, dados["ponto"])
    afastamentos_de_dict(funcionario, dados)
    if dados.get("rescisao"):
        funcionario._registrar_rescisao(rescisao_de_dict(dados["rescisao"]))
    empresa.adicionar_funcionario(funcionario)
    return funcionario


def folha_de_dict(dados: dict) -> FolhaDePagamento:
    """Recria uma folha com os holerites gravados, sem recalcular nada.

    Um holerite é um documento do passado: ele volta exatamente como
    foi gravado, mesmo que as tabelas ou os salários tenham mudado.
    """

    competencia = Competencia.de_texto(dados["competencia"])
    tipo = TipoFolha[dados.get("tipo", "MENSAL")]
    holerites = []
    for item in dados["holerites"]:
        holerite = Holerite(competencia, item["matricula"], item["nome"],
                            item["cargo"], item["setor"], item["vinculo"],
                            tipo)
        for linha in itens_de_lista(item["itens"]):
            holerite.adicionar(linha)
        holerites.append(holerite)
    folha = FolhaDePagamento(competencia, holerites, tipo,
                             dados.get("tabela_ano"))
    folha._restaurar_status(StatusFolha[dados["status"]],
                            dados["gerada_por"], dados["aprovada_por"],
                            dados["paga_por"])
    return folha


def reajuste_de_dict(empresa: Empresa, dados: dict) -> SolicitacaoReajuste:
    """Recria um pedido de reajuste, com o status."""

    # O pedido precisa ser de alguém da empresa: se a matrícula não
    # existe, buscar_por_matricula lança FuncionarioNaoEncontrado.
    empresa.buscar_por_matricula(dados["matricula"])
    cargo = dados["novo_cargo"]
    pedido = SolicitacaoReajuste(
        dados["matricula"], dados["nome"], Decimal(dados["salario_atual"]),
        Decimal(dados["novo_salario"]), dados["justificativa"],
        empresa.buscar_cargo(cargo) if cargo else None,
        date.fromisoformat(dados["data_pedido"]), dados["solicitado_por"])
    status_de_dict(pedido, dados)
    return pedido


def candidato_de_dict(dados: dict) -> Candidato:
    """Recria um candidato de fora."""

    return Candidato(dados["nome"], dados["cpf"], dados["email"],
                     dados["telefone"],
                     date.fromisoformat(dados["cadastrado_em"]))


def vaga_de_dict(empresa: Empresa, dados: dict) -> Vaga:
    """Recria a vaga e as candidaturas.

    As candidaturas entram como se a vaga estivesse aberta (receber()
    só aceita vaga aberta); o status gravado volta no fim.
    """

    def data(texto: str | None) -> date | None:
        """O texto como date, ou None."""

        return date.fromisoformat(texto) if texto else None

    vaga = Vaga(dados["codigo"], empresa.buscar_cargo(dados["cargo"]),
                empresa.buscar_setor(dados["setor"]), dados["descricao"],
                dados["interna"], date.fromisoformat(dados["criada_em"]),
                dados["solicitada_por"])
    vaga._restaurar(StatusVaga.ABERTA, None, None, "")
    for item in dados["candidaturas"]:
        if item["matricula"] is not None:
            pessoa = empresa.buscar_por_matricula(item["matricula"])
        else:
            pessoa = empresa.buscar_candidato(item["cpf"])
            if pessoa is None:
                raise ArquivoInvalido(
                    f"Candidatura de um CPF fora do cadastro na vaga "
                    f"{vaga.codigo}")
        historico = [RegistroEtapa(EtapaSeletiva[r["etapa"]],
                                   date.fromisoformat(r["data"]),
                                   r["observacao"], r["por"])
                     for r in item["historico"]]
        candidatura = Candidatura(pessoa, historico[0].data)
        candidatura._restaurar_historico(historico)
        vaga.receber(candidatura)
    vaga._restaurar(StatusVaga[dados["status"]], data(dados["aberta_em"]),
                    data(dados["encerrada_em"]), dados["motivo"])
    return vaga


def empresa_de_dict(dados: dict) -> Empresa:
    """Recria a empresa inteira. Erros viram ArquivoInvalido."""

    if dados.get("versao") not in VERSOES_ACEITAS:
        raise ArquivoInvalido(
            f"Versão de arquivo desconhecida: {dados.get('versao')!r}")
    try:
        empresa = Empresa(dados["nome"])
        for setor in dados["setores"]:
            empresa.adicionar_setor(Setor(setor["nome"]))
        for cargo in dados["cargos"]:
            empresa.adicionar_cargo(Cargo(cargo["nome"],
                                          cargo["salario_minimo"],
                                          cargo["salario_maximo"]))
        gestores = []
        for item in dados["funcionarios"]:
            funcionario = funcionario_de_dict(empresa, item)
            if item.get("setor_gerido"):
                gestores.append((funcionario, item["setor_gerido"]))
        # Os setores geridos vêm por último, com todos já carregados.
        for gestor, nome_setor in gestores:
            gestor._assumir(empresa.buscar_setor(nome_setor))
        empresa._restaurar_registro(
            [evento_de_dict(e) for e in dados.get("registro", [])])
        for folha in dados.get("folhas", []):
            empresa.guardar_folha(folha_de_dict(folha))
        for item in dados.get("reajustes", []):
            empresa.adicionar_reajuste(reajuste_de_dict(empresa, item))
        for item in dados.get("candidatos", []):
            empresa.adicionar_candidato(candidato_de_dict(item))
        for item in dados.get("vagas", []):
            empresa.adicionar_vaga(vaga_de_dict(empresa, item))
    except ErroRH as e:
        raise ArquivoInvalido(f"Dado inconsistente no arquivo: {e}") from e
    # InvalidOperation é o erro do Decimal("abc"): um texto que não é
    # número no lugar de um valor em dinheiro.
    except (KeyError, TypeError, ValueError, IndexError,
            InvalidOperation) as e:
        raise ArquivoInvalido(f"Campo faltando ou com formato errado: "
                              f"{e}") from e
    return empresa


# ---------------- arquivo ----------------
def salvar(empresa: Empresa, caminho: Path):
    """Grava a empresa no arquivo, sem risco de deixá-lo pela metade.

    Primeiro grava tudo num arquivo temporário. Depois, guarda a versão
    anterior como .bak e troca o temporário pelo definitivo. Se o
    programa cair no meio da gravação, o arquivo antigo continua lá.
    """

    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".tmp")
    with open(temporario, "w", encoding="utf-8") as arquivo:
        # ensure_ascii=False mantém os acentos legíveis no arquivo.
        json.dump(empresa_para_dict(empresa), arquivo, ensure_ascii=False,
                  indent=2)
    if caminho.exists():
        os.replace(caminho, caminho.with_suffix(".bak"))
    os.replace(temporario, caminho)


def carregar(caminho: Path) -> Empresa:
    """Lê a empresa do arquivo. Levanta ArquivoInvalido se não der."""

    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except json.JSONDecodeError as e:
        raise ArquivoInvalido(f"O arquivo não é um JSON válido: {e}") from e
    return empresa_de_dict(dados)
