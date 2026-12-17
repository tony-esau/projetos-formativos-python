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
from decimal import Decimal
from pathlib import Path

from rh.excecoes import ArquivoInvalido, ErroRH
from rh.ferias.solicitacao_ferias import SolicitacaoFerias
from rh.folha.competencia import Competencia
from rh.folha.folha_pagamento import FolhaDePagamento, StatusFolha
from rh.folha.holerite import Holerite
from rh.folha.item_holerite import ItemHolerite, TipoItem
from rh.folha.vinculo import VINCULOS
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor
from rh.ponto.afastamento import Afastamento, TipoAfastamento
from rh.ponto.atestado import Atestado
from rh.ponto.banco_de_horas import BancoDeHoras
from rh.ponto.registro_ponto import RegistroPonto, TipoRegistro
from rh.solicitacao import StatusSolicitacao

VERSAO = 8
# Arquivos que ainda sabemos ler. Os campos que surgiram depois ficam
# desconhecidos (None ou vazios) ao ler um arquivo mais antigo:
# - versão 1: sem o horário dos eventos;
# - versão 2: sem quem fez cada mudança e sem o registro da empresa;
# - versão 3: sem as férias;
# - versão 4: sem o ponto (o controle começa no dia da leitura);
# - versão 5: sem atestados e afastamentos;
# - versão 6: sem o vínculo (todos eram CLT);
# - versão 7: sem dependentes e sem folhas de pagamento.
VERSOES_ACEITAS = {1, 2, 3, 4, 5, 6, 7, 8}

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
    }
    if isinstance(funcionario, Gestor):
        gerido = funcionario.setor_gerido
        dados["setor_gerido"] = gerido.nome if gerido else None
    return dados


def holerite_para_dict(holerite: Holerite) -> dict:
    """Um holerite como dicionário, com a fotografia da pessoa."""

    return {"matricula": holerite.matricula, "nome": holerite.nome,
            "cargo": holerite.cargo, "setor": holerite.setor,
            "vinculo": holerite.vinculo,
            "itens": [{"descricao": i.descricao, "tipo": i.tipo.name,
                       "valor": str(i.valor)} for i in holerite.itens()]}


def folha_para_dict(folha: FolhaDePagamento) -> dict:
    """Uma folha de pagamento como dicionário."""

    return {"competencia": folha.competencia.chave(),
            "status": folha.status.name,
            "gerada_por": folha.gerada_por,
            "aprovada_por": folha.aprovada_por,
            "paga_por": folha.paga_por,
            "holerites": [holerite_para_dict(h) for h in folha.holerites()]}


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
        dados["senha"], dados.get("dependentes_ir", 0))
    for pedido in dados.get("ferias", []):
        ferias_de_dict(funcionario, pedido)
    if "ponto" in dados:
        ponto_de_dict(funcionario, dados["ponto"])
    afastamentos_de_dict(funcionario, dados)
    empresa.adicionar_funcionario(funcionario)
    return funcionario


def folha_de_dict(dados: dict) -> FolhaDePagamento:
    """Recria uma folha com os holerites gravados, sem recalcular nada.

    Um holerite é um documento do passado: ele volta exatamente como
    foi gravado, mesmo que as tabelas ou os salários tenham mudado.
    """

    competencia = Competencia.de_texto(dados["competencia"])
    holerites = []
    for item in dados["holerites"]:
        holerite = Holerite(competencia, item["matricula"], item["nome"],
                            item["cargo"], item["setor"], item["vinculo"])
        for linha in item["itens"]:
            holerite.adicionar(ItemHolerite(linha["descricao"],
                                            TipoItem[linha["tipo"]],
                                            Decimal(linha["valor"])))
        holerites.append(holerite)
    folha = FolhaDePagamento(competencia, holerites)
    folha._restaurar_status(StatusFolha[dados["status"]],
                            dados["gerada_por"], dados["aprovada_por"],
                            dados["paga_por"])
    return folha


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
    except ErroRH as e:
        raise ArquivoInvalido(f"Dado inconsistente no arquivo: {e}") from e
    except (KeyError, TypeError, ValueError) as e:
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
