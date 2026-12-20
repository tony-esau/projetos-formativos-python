"""Cadastra vários funcionários de uma vez a partir de uma planilha.

O caminho tem três passos, separados para cada um poder ser testado:

1. ler: transforma o arquivo (xlsx ou CSV) numa lista de dicionários,
   um por linha, com os títulos das colunas como chaves;
2. conferir: confere cada linha contra as regras e a empresa, sem
   mudar nada, e separa as linhas boas dos erros;
3. importar: admite as pessoas das linhas boas.

Assim, o RH vê os erros antes de confirmar, e nenhuma linha com
problema entra pela metade.
"""

import csv
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from rh.dinheiro import texto_para_decimal
from rh.excecoes import ArquivoInvalido, ErroRH
from rh.folha.vinculo import (Vinculo, VinculoCLT, VinculoEstagio,
                              VinculoPJ)
from rh.formatacao import formatar_moeda
from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.texto import normalizar
from rh.validacao import validar_cpf, validar_email, validar_telefone

# As colunas do modelo, na ordem; as obrigatórias vêm primeiro.
COLUNAS = ("Nome", "CPF", "Cargo", "Setor", "Salário", "Admissão",
           "Vínculo", "E-mail", "Telefone", "Dependentes")
OBRIGATORIAS = COLUNAS[:6]

# Outros jeitos de escrever o título de uma coluna (sem acento e em
# minúsculas, como normalizar() deixa).
APELIDOS = {"data de admissao": "admissao", "email": "e-mail",
            "salario base": "salario", "celular": "telefone",
            "tipo de vinculo": "vinculo"}

VINCULOS = {"clt": VinculoCLT, "estagio": VinculoEstagio,
            "pj": VinculoPJ}


@dataclass
class LinhaValida:
    """Os dados de uma linha já conferidos e convertidos."""

    numero: int
    nome: str
    cpf: str
    cargo: Cargo
    setor: Setor
    salario: Decimal
    admissao: date
    vinculo: Vinculo
    email: str | None = None
    telefone: str | None = None
    dependentes: int = 0


@dataclass
class ErroDeLinha:
    """Uma linha recusada e o porquê."""

    numero: int
    nome: str
    motivos: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        """'Linha 4 (Ana Souza): CPF inválido; setor não existe'."""

        quem = f" ({self.nome})" if self.nome else ""
        return f"Linha {self.numero}{quem}: {'; '.join(self.motivos)}"


# ---------------- 1. ler ----------------
def chave(titulo) -> str:
    """O título da coluna sem acento nem maiúsculas: 'Salário' vira
    'salario', e os apelidos viram o nome do modelo."""

    texto = normalizar(str(titulo or ""))
    return APELIDOS.get(texto, texto)


def _texto(valor) -> str:
    """Uma célula como texto: datas no formato brasileiro e números
    inteiros sem o '.0' que a planilha acrescenta."""

    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return f"{valor:%d/%m/%Y}"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def _ler_csv(caminho: Path) -> list[list[str]]:
    """As linhas de um CSV, com ';' ou ',' separando as colunas.

    O Sniffer do módulo csv olha o começo do arquivo e descobre qual
    separador foi usado.
    """

    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        amostra = arquivo.read(4096)
        arquivo.seek(0)
        try:
            separador = csv.Sniffer().sniff(amostra, ";,").delimiter
        except csv.Error:
            separador = ";"
        return list(csv.reader(arquivo, delimiter=separador))


def _ler_xlsx(caminho: Path) -> list[list[str]]:
    """As linhas da primeira aba de uma planilha do Excel.

    O openpyxl é importado só aqui: quem só usa CSV não precisa dele.
    data_only=True traz o resultado das fórmulas, e não a fórmula.
    """

    from openpyxl import load_workbook

    aba = load_workbook(caminho, read_only=True, data_only=True).worksheets[0]
    return [[_texto(valor) for valor in linha]
            for linha in aba.iter_rows(values_only=True)]


def ler(caminho: Path) -> list[tuple[int, dict[str, str]]]:
    """As linhas de dados do arquivo: (número na planilha, dicionário).

    O cabeçalho é a primeira linha que tem uma coluna 'Nome'; o que vem
    antes (um título, por exemplo) é ignorado, assim como as linhas
    vazias.
    """

    caminho = Path(caminho)
    if not caminho.exists():
        raise ArquivoInvalido(f"Arquivo não encontrado: {caminho}")
    extensao = caminho.suffix.lower()
    if extensao == ".csv":
        linhas = _ler_csv(caminho)
    elif extensao in (".xlsx", ".xlsm"):
        linhas = _ler_xlsx(caminho)
    else:
        raise ArquivoInvalido("Use uma planilha .xlsx ou um arquivo .csv.")
    for indice, linha in enumerate(linhas):
        titulos = [chave(t) for t in linha]
        if "nome" in titulos:
            break
    else:
        raise ArquivoInvalido("Não achei o cabeçalho: falta a coluna Nome.")
    faltam = [c for c in OBRIGATORIAS if chave(c) not in titulos]
    if faltam:
        raise ArquivoInvalido(f"Faltam as colunas: {', '.join(faltam)}.")
    dados = []
    for numero, linha in enumerate(linhas[indice + 1:], start=indice + 2):
        valores = {t: _texto(v) for t, v in zip(titulos, linha) if t}
        if any(valores.values()):
            dados.append((numero, valores))
    return dados


# ---------------- 2. conferir ----------------
def _data(texto: str) -> date:
    """'05/03/2024' (ou '2024-03-05') vira date."""

    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S",
                    "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    raise ValueError(texto)


def conferir_linha(numero: int, valores: dict[str, str], empresa: Empresa,
                   hoje: date) -> LinhaValida | ErroDeLinha:
    """Confere uma linha inteira e junta todos os problemas dela.

    Cada campo é conferido mesmo depois de um erro, para o RH corrigir
    a linha de uma vez só.
    """

    nome = valores.get("nome", "").strip()
    erro = ErroDeLinha(numero, nome)
    campos = {}

    def tentar(campo: str, funcao):
        """Roda a conversão e guarda o resultado ou o motivo do erro."""

        try:
            campos[campo] = funcao()
        except (ErroRH, ValueError, KeyError):
            erro.motivos.append(_MOTIVOS[campo](valores))

    for campo in OBRIGATORIAS:
        if not valores.get(chave(campo)):
            erro.motivos.append(f"falta {campo.lower()}")
    if erro.motivos:
        return erro
    tentar("cpf", lambda: validar_cpf(valores["cpf"]))
    tentar("cargo", lambda: empresa.buscar_cargo(valores["cargo"]))
    tentar("setor", lambda: empresa.buscar_setor(valores["setor"]))
    tentar("salario", lambda: texto_para_decimal(valores["salario"]))
    tentar("admissao", lambda: _data(valores["admissao"]))
    tentar("vinculo", lambda: VINCULOS[
        normalizar(valores.get("vinculo") or "CLT")]())
    if valores.get("e-mail"):
        tentar("e-mail", lambda: validar_email(valores["e-mail"]))
    if valores.get("telefone"):
        tentar("telefone", lambda: validar_telefone(valores["telefone"]))
    tentar("dependentes", lambda: int(valores.get("dependentes") or 0))

    if "cpf" in campos and empresa.cpf_em_uso(campos["cpf"]):
        erro.motivos.append("já existe um funcionário ativo com este CPF")
    if "admissao" in campos and campos["admissao"] > hoje:
        erro.motivos.append("a admissão não pode ser depois de hoje")
    if "cargo" in campos and "salario" in campos:
        cargo, salario = campos["cargo"], campos["salario"]
        if not cargo.salario_minimo <= salario <= cargo.salario_maximo:
            erro.motivos.append(
                f"salário fora da faixa do cargo {cargo.nome} "
                f"({_faixa(cargo)})")
    if campos.get("dependentes", 0) < 0:
        erro.motivos.append("dependentes não pode ser negativo")
    if erro.motivos:
        return erro
    return LinhaValida(numero, nome, campos["cpf"], campos["cargo"],
                       campos["setor"], campos["salario"],
                       campos["admissao"], campos["vinculo"],
                       campos.get("e-mail"), campos.get("telefone"),
                       campos["dependentes"])


def _faixa(cargo: Cargo) -> str:
    """'de R$ 3.000,00 a R$ 5.500,00'."""

    return (f"de {formatar_moeda(cargo.salario_minimo)} a "
            f"{formatar_moeda(cargo.salario_maximo)}")


# O texto de cada erro de campo. Cada função recebe os valores da linha
# e devolve a frase, com o valor que veio errado.
_MOTIVOS = {
    "cpf": lambda v: f"CPF inválido ({v['cpf']})",
    "cargo": lambda v: f"o cargo {v['cargo']} não existe",
    "setor": lambda v: f"o setor {v['setor']} não existe",
    "salario": lambda v: f"salário inválido ({v['salario']})",
    "admissao": lambda v: (f"admissão inválida ({v['admissao']}), use "
                           f"dd/mm/aaaa"),
    "vinculo": lambda v: (f"vínculo inválido ({v.get('vinculo')}), use "
                          f"CLT, Estágio ou PJ"),
    "e-mail": lambda v: f"e-mail inválido ({v['e-mail']})",
    "telefone": lambda v: f"telefone inválido ({v['telefone']})",
    "dependentes": lambda v: f"dependentes inválido "
                             f"({v.get('dependentes')})",
}


def conferir(linhas: list[tuple[int, dict[str, str]]], empresa: Empresa,
             hoje: date | None = None
             ) -> tuple[list[LinhaValida], list[ErroDeLinha]]:
    """Separa as linhas boas dos erros, sem mudar nada na empresa.

    Também recusa um CPF repetido dentro da própria planilha: só a
    primeira linha com ele vale.
    """

    hoje = hoje or date.today()
    validas, erros = [], []
    vistos: dict[str, int] = {}
    for numero, valores in linhas:
        resultado = conferir_linha(numero, valores, empresa, hoje)
        if isinstance(resultado, LinhaValida):
            if resultado.cpf in vistos:
                erros.append(ErroDeLinha(
                    numero, resultado.nome,
                    [f"CPF repetido (já está na linha "
                     f"{vistos[resultado.cpf]})"]))
                continue
            vistos[resultado.cpf] = numero
            validas.append(resultado)
        else:
            erros.append(resultado)
    return validas, erros


# ---------------- 3. importar ----------------
def importar(analista: AnalistaRH, validas: list[LinhaValida]
             ) -> tuple[list[Funcionario], list[ErroDeLinha]]:
    """Admite as pessoas das linhas boas, pelas mãos do analista.

    Cada admissão passa pelas mesmas regras de uma admissão pela tela.
    Se alguma ainda assim for recusada, ela vira um erro e as outras
    continuam.
    """

    admitidos, erros = [], []
    for linha in validas:
        try:
            pessoa = analista.admitir(linha.nome, linha.cpf, linha.cargo,
                                      linha.setor, linha.salario,
                                      linha.admissao, linha.email,
                                      linha.telefone, linha.vinculo)
            if linha.dependentes:
                analista.definir_dependentes(pessoa, linha.dependentes)
        except ErroRH as e:
            erros.append(ErroDeLinha(linha.numero, linha.nome, [str(e)]))
        else:
            admitidos.append(pessoa)
    return admitidos, erros


# ---------------- o modelo ----------------
def exemplo_de_linha(empresa: Empresa) -> list[str]:
    """Uma linha de exemplo com um cargo e um setor que existem."""

    cargo = empresa.cargos()[0] if empresa.cargos() else None
    setor = empresa.setores()[0] if empresa.setores() else None
    salario = (cargo.salario_minimo if cargo else Decimal("3000"))
    return ["Maria da Silva", "529.982.247-25",
            cargo.nome if cargo else "Analista",
            setor.nome if setor else "TI",
            f"{salario:.2f}".replace(".", ","), "02/01/2026", "CLT",
            "maria.silva@email.com", "(88) 99999-1234", "0"]


def salvar_modelo_csv(empresa: Empresa, caminho: Path) -> Path:
    """O modelo em CSV: o cabeçalho e uma linha de exemplo."""

    with open(caminho, "w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(COLUNAS)
        escritor.writerow(exemplo_de_linha(empresa))
    return Path(caminho)


def salvar_modelo_xlsx(empresa: Empresa, caminho: Path) -> Path:
    """O modelo no Excel: a aba para preencher e uma aba de instruções
    com os cargos (e as faixas) e os setores que existem."""

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    from rh.exportacao.excel import AZUL

    planilha = Workbook()
    aba = planilha.active
    aba.title = "Funcionários"
    aba.append(list(COLUNAS))
    aba.append(exemplo_de_linha(empresa))
    for numero, titulo in enumerate(COLUNAS, start=1):
        celula = aba.cell(1, numero)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor=AZUL)
        letra = celula.column_letter
        aba.column_dimensions[letra].width = max(14, len(titulo) + 4)
    aba.column_dimensions["A"].width = 26
    aba.freeze_panes = "A2"

    ajuda = planilha.create_sheet("Instruções")
    ajuda.append(["Como preencher"])
    ajuda["A1"].font = Font(bold=True, size=14, color=AZUL)
    for texto in (
            "Uma pessoa por linha. Apague a linha de exemplo antes de "
            "importar.",
            "Obrigatórias: Nome, CPF, Cargo, Setor, Salário e Admissão.",
            "Salário: 4500,00 ou 4.500,00. Admissão: dd/mm/aaaa.",
            "Vínculo: CLT, Estágio ou PJ (vazio vale CLT).",
            "Cargo e setor precisam já existir, com estes nomes:"):
        ajuda.append([texto])
    ajuda.append([])
    ajuda.append(["Cargo", "Salário mínimo", "Salário máximo"])
    for cargo in empresa.cargos():
        ajuda.append([cargo.nome, float(cargo.salario_minimo),
                      float(cargo.salario_maximo)])
    ajuda.append([])
    ajuda.append(["Setores"])
    for setor in empresa.setores():
        ajuda.append([setor.nome])
    ajuda.column_dimensions["A"].width = 30
    ajuda.column_dimensions["B"].width = 16
    ajuda.column_dimensions["C"].width = 16
    planilha.save(caminho)
    return Path(caminho)
