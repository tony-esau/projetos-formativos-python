"""O programa principal: abre a empresa, faz a entrada e abre o menu.

Os dados ficam em dados/empresa.json e são salvos depois de cada ação
que dá certo. Para começar do zero, basta apagar esse arquivo.
"""

from collections.abc import Callable
from pathlib import Path

from rh.armazenamento.backup import backup_do_dia
from rh.armazenamento.json_empresa import carregar, salvar
from rh.excecoes import ErroRH
from rh.formatacao import formatar_data_por_extenso
from rh.organizacao.empresa import Empresa
from rh.pessoas.analista_rh import AnalistaRH
from rh.pessoas.funcionario import Funcionario
from rh.rotinas.agendador import AgendadorRotinas

from interface import entrada, tela
from interface.backups import DadosRestaurados
from interface.configuracao import configurar_empresa
from interface.estilo import pintar
from interface.exemplo import empresa_de_exemplo
from interface.menu import Opcao, mostrar_itens
from interface.menu_funcionario import menu_funcionario
from interface.menu_rh import menu_rh

# __file__ é o caminho deste arquivo. Subindo duas pastas, chega-se à
# raiz do projeto, seja qual for a pasta de onde o programa foi aberto.
RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_DADOS = RAIZ / "dados" / "empresa.json"


def criar_empresa() -> Empresa:
    """Pergunta se usa a empresa de exemplo ou configura uma nova."""

    tela.limpar()
    tela.tela_inicial()
    tela.secao("Primeiro uso")
    tela.texto("Ainda não há dados salvos. Como você quer começar?\n")
    mostrar_itens([Opcao("Usar a empresa de exemplo (30 pessoas e um ano "
                         "de dados)", lambda: None),
                   Opcao("Configurar uma empresa nova", lambda: None)],
                  "Sair")
    escolha = entrada.ler_inteiro("\nOpção", 0, 2)
    if escolha == 0:
        raise KeyboardInterrupt
    if escolha == 1:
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

    tela.secao("Primeiro acesso")
    tela.texto(f"Olá, {usuario.nome}! Crie uma senha com pelo menos 6 "
               f"caracteres.")
    tela.info("O que você digita não aparece na tela, por segurança.\n")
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
        ativos = len(empresa.funcionarios_ativos())
        tela.tela_inicial((
            pintar(empresa.nome, "negrito"),
            formatar_data_por_extenso(entrada.hoje()),
            pintar(f"{ativos} funcionário(s) ativo(s)", "fraco")))
        tela.secao("Entrar")
        tela.info("Digite a sua matrícula e, depois, a senha.")
        tela.info("Enter sem digitar nada fecha o programa.")
        texto = entrada.ler_texto("\nMatrícula", obrigatorio=False)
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
               salvar_tudo: Callable[[], None],
               arquivo: Path | None = None):
    """Roda as rotinas e abre o menu certo para quem entrou.

    As rotinas rodam a cada entrada, para os avisos estarem sempre em
    dia; cada pessoa vê só os avisos do seu papel.
    """

    alertas = AgendadorRotinas(empresa).executar(entrada.hoje())
    usuario.esquecer_avisos_antigos({a.chave for a in alertas})
    avisos = AgendadorRotinas.visiveis_para(usuario, alertas)
    if isinstance(usuario, AnalistaRH):
        menu_rh(empresa, usuario, salvar_tudo, avisos, arquivo)
    else:
        menu_funcionario(usuario, salvar_tudo, avisos, empresa)


def main(arquivo: Path = ARQUIVO_DADOS):
    """Roda o sistema até alguém sair com Enter vazio ou Ctrl+C."""

    try:
        empresa = abrir_empresa(arquivo)
        # Na primeira entrada do dia, uma cópia de segurança.
        backup_do_dia(arquivo)

        def salvar_tudo():
            """Salva a empresa no arquivo (função interna do main).

            A função lê a variável empresa na hora de salvar: depois de
            restaurar um backup, ela já aponta para a empresa nova.
            """

            salvar(empresa, arquivo)

        while (usuario := entrar(empresa, salvar_tudo)) is not None:
            try:
                abrir_menu(empresa, usuario, salvar_tudo, arquivo)
            except DadosRestaurados:
                empresa = carregar(arquivo)
    except ErroRH as e:
        # Só chega aqui um erro ao abrir o arquivo de dados.
        tela.erro(f"{e}\nArquivo:")
        tela.caminho(str(arquivo))
    except (KeyboardInterrupt, EOFError):
        tela.texto()
    tela.texto()
    tela.caixa(["Sessão encerrada. Até logo!"],
               largura_total=min(tela.largura() - 2, 60))
