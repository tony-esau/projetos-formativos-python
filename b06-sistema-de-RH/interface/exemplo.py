"""Uma empresa de exemplo, para testar o sistema sem digitar tudo.

Os nomes são inventados, e os CPFs foram gerados só para passar na
validação: não são de ninguém.
"""

from datetime import date
from decimal import Decimal

from rh.organizacao.cargo import Cargo
from rh.organizacao.empresa import Empresa
from rh.organizacao.setor import Setor
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.gerente_rh import GerenteRH


def empresa_de_exemplo() -> Empresa:
    """Monta uma empresa com setores, cargos e oito pessoas.

    Matrícula 1: gerente de RH. Matrícula 2: analista de RH.
    Matrícula 4: gestora do setor de TI. As outras são funcionários.
    """

    empresa = Empresa("Cariri Tecnologia Ltda")
    for nome in ("RH", "Financeiro", "TI", "Vendas"):
        empresa.adicionar_setor(Setor(nome))

    # A gerente é cadastrada direto: alguém precisa existir para
    # admitir os outros. Depois, todos entram pelas mãos do RH.
    rh = empresa.buscar_setor("RH")
    gerente = GerenteRH(empresa, "Carla Lima", "526.018.159-06", 1,
                        _cargo(empresa, "Gerente de RH", 7000, 12000), rh,
                        Decimal("9500"), date(2019, 2, 4),
                        email="carla.lima@cariritec.com.br")
    empresa.adicionar_funcionario(gerente)
    analista = AnalistaRH(empresa, "Davi Melo", "083.016.613-05", 2,
                          _cargo(empresa, "Analista de RH", 3000, 6000),
                          rh, Decimal("4200"), date(2021, 7, 12),
                          telefone="(88) 99812-3456")
    empresa.adicionar_funcionario(analista)

    analista_fin = gerente.cadastrar_cargo("Analista financeiro", 3000,
                                           5500)
    dev = gerente.cadastrar_cargo("Desenvolvedor", 4000, 9000)
    vendedor = gerente.cadastrar_cargo("Vendedor", 1800, 3500)
    gerente.cadastrar_cargo("Coordenador", 6000, 10000)

    analista.admitir("Bruno Reis", "186.091.390-34", analista_fin,
                     empresa.buscar_setor("Financeiro"), Decimal("4100"),
                     date(2022, 3, 1), email="bruno.reis@cariritec.com.br")
    ana = analista.admitir("Ana Souza", "996.030.824-30", dev,
                           empresa.buscar_setor("TI"), Decimal("7800"),
                           date(2020, 9, 14))
    analista.admitir("Elias Nunes", "628.194.821-12", dev,
                     empresa.buscar_setor("TI"), Decimal("5200"),
                     date(2023, 1, 9))
    analista.admitir("Fernanda Alves", "993.518.190-19", vendedor,
                     empresa.buscar_setor("Vendas"), Decimal("2600"),
                     date(2024, 5, 20))
    gustavo = analista.admitir("Gustavo Prado", "937.865.797-41",
                               vendedor, empresa.buscar_setor("Vendas"),
                               Decimal("2200"), date(2022, 11, 3))
    analista.admitir("Helena Rocha", "543.231.948-97", dev,
                     empresa.buscar_setor("TI"), Decimal("4500"),
                     date(2025, 2, 17))

    gerente.promover_a_gestor(ana, empresa.buscar_setor("TI"))
    analista.reajustar_salario(gustavo, Decimal("2450"))
    analista.desligar(gustavo, date(2026, 6, 30))
    return empresa


def _cargo(empresa: Empresa, nome: str, minimo: int,
           maximo: int) -> Cargo:
    """Cria e cadastra um cargo antes de existir alguém do RH."""

    cargo = Cargo(nome, Decimal(minimo), Decimal(maximo))
    empresa.adicionar_cargo(cargo)
    return cargo