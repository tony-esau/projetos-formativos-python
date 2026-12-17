"""O programa principal: abre a empresa, faz a entrada e abre o menu.

Os dados ficam em dados/empresa.json e são salvos depois de cada ação
que dá certo. Para começar do zero, basta apagar esse arquivo.
"""

from collections.abc import Callable
from pathlib import Path

from rh.armazenamento.json_empresa import carregar, salvar
from rh.excecoes import ErroRH
from rh.organizacao.empresa import Empresa
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.rotinas.agendador import AgendadorRotinas

from interface import entrada, tela
from interface.configuracao import configurar_empresa
from interface.exemplo import empresa_de_exemplo
from interface.menu_funcionario import menu_funcionario
from interface.menu_rh import menu_rh

# __file__ é o caminho deste arquivo. Subindo duas pastas, chega-se à
# raiz do projeto, seja qual for a pasta de onde o programa foi aberto.
RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_DADOS = RAIZ / "dados" / "empresa.json"


def criar_empresa() -> Empresa:
    """Pergunta se usa a empresa de exemplo ou configura uma nova."""

    tela.limpar()
    tela.cabecalho("Sistema de RH")
    print("Nenhum dado salvo ainda.\n")
    print("  1. Usar a empresa de exemplo")
    print("  2. Configurar uma empresa nova")
    if entrada.ler_inteiro("\nOpção", 1, 2) == 1:
        return empresa_de_exemplo()
    return configurar_empresa()


def abrir_empresa(arquivo: Path) -> Empresa:
    """Carrega a empresa do arquivo, ou cria uma e já salva."""

    if arquivo.exists():
        return carregar(arquivo)
    empresa = criar_empresa()
    salvar(empresa, arquivo)
    return empresa


def primeiro_acesso(usuario: Funcionario) -> bool:
    """Cria a senha de quem ainda não tem. True se deu certo."""

    print(f"\nOlá, {usuario.nome}! Este é o seu primeiro acesso.")
    print("Crie uma senha com pelo menos 6 caracteres.\n")
    nova = entrada.ler_senha("Senha nova")
    if entrada.ler_senha("Repita a senha") != nova:
        tela.erro("As duas senhas não são iguais.")
        return False
    usuario.definir_senha(nova)
    tela.sucesso("Senha criada.")
    return True


def autenticar(usuario: Funcionario) -> bool:
    """Confere a senha, ou cria uma no primeiro acesso."""

    if not usuario.tem_senha:
        return primeiro_acesso(usuario)
    if usuario.confere_senha(entrada.ler_senha()):
        return True
    tela.erro("Senha incorreta.")
    return False


def entrar(empresa: Empresa,
           ao_criar_senha: Callable[[], None] = lambda: None
           ) -> Funcionario | None:
    """Pede matrícula e senha até alguém entrar. None quer dizer sair.

    ao_criar_senha é chamada quando alguém cria a senha no primeiro
    acesso, para a senha nova ser salva no arquivo.
    """

    while True:
        tela.limpar()
        tela.cabecalho(str(empresa))
        texto = entrada.ler_texto("Matrícula para entrar (Enter sai)",
                                  obrigatorio=False)
        if texto is None:
            return None
        try:
            usuario = empresa.buscar_por_matricula(int(texto))
            if not usuario.ativo:
                tela.erro(f"{usuario.nome} foi desligado(a) e não pode "
                          f"entrar.")
            else:
                tinha_senha = usuario.tem_senha
                if autenticar(usuario):
                    if not tinha_senha:
                        ao_criar_senha()
                        entrada.pausar()
                    return usuario
        except ValueError:
            tela.erro("A matrícula é um número.")
        except ErroRH as e:
            tela.erro(str(e))
        entrada.pausar()


def abrir_menu(empresa: Empresa, usuario: Funcionario,
               salvar_tudo: Callable[[], None]):
    """Roda as rotinas e abre o menu certo para quem entrou.

    As rotinas rodam a cada entrada, para os avisos estarem sempre em
    dia; cada pessoa vê só os avisos do seu papel.
    """

    alertas = AgendadorRotinas(empresa).executar(entrada.hoje())
    avisos = AgendadorRotinas.visiveis_para(usuario, alertas)
    if isinstance(usuario, AnalistaRH):
        menu_rh(empresa, usuario, salvar_tudo, avisos)
    else:
        menu_funcionario(usuario, salvar_tudo, avisos, empresa)


def main(arquivo: Path = ARQUIVO_DADOS):
    """Roda o sistema até alguém sair com Enter vazio ou Ctrl+C."""

    try:
        empresa = abrir_empresa(arquivo)

        def salvar_tudo():
            """Salva a empresa no arquivo (função interna do main)."""

            salvar(empresa, arquivo)

        while (usuario := entrar(empresa, salvar_tudo)) is not None:
            abrir_menu(empresa, usuario, salvar_tudo)
    except ErroRH as e:
        # Só chega aqui um erro ao abrir o arquivo de dados.
        tela.erro(f"{e}\nArquivo: {arquivo}")
    except (KeyboardInterrupt, EOFError):
        print()
    print("Até logo!")
