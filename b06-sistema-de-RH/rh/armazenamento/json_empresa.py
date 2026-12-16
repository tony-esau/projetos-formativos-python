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
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.evento_historico import EventoHistorico, TipoEvento
from rh.pessoas.funcionario import Funcionario
from rh.pessoas.gerente_rh import GerenteRH
from rh.pessoas.gestor import Gestor

VERSAO = 3
# Arquivos que ainda sabemos ler. Os campos que surgiram depois ficam
# desconhecidos (None ou vazios) ao ler um arquivo mais antigo:
# - versão 1: sem o horário dos eventos;
# - versão 2: sem quem fez cada mudança e sem o registro da empresa.
VERSOES_ACEITAS = {1, 2, 3}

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
        "data_admissao": funcionario.data_admissao.isoformat(),
        "data_desligamento": (funcionario.data_desligamento.isoformat()
                              if funcionario.data_desligamento else None),
        "senha": funcionario._senha,
        "historico": [evento_para_dict(e) for e in funcionario.historico()],
    }
    if isinstance(funcionario, Gestor):
        gerido = funcionario.setor_gerido
        dados["setor_gerido"] = gerido.nome if gerido else None
    return dados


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
    funcionario = classe(*argumentos)

    desligamento = dados["data_desligamento"]
    funcionario._restaurar(
        Decimal(dados["salario"]),
        [evento_de_dict(e) for e in dados["historico"]],
        date.fromisoformat(desligamento) if desligamento else None,
        dados["senha"])
    empresa.adicionar_funcionario(funcionario)
    return funcionario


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