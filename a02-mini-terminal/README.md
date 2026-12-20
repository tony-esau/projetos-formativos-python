# A02 · Mini terminal em Python

Um terminal feito em Python, com comandos em português. Navega pelas
pastas, mexe em arquivos com uma lixeira que permite desfazer, guarda o
histórico entre sessões, tem pastas favoritas e apelidos, encadeia
comandos com `&&`, redireciona a saída com `>` e executa os programas do
sistema. Usa apenas a biblioteca padrão do Python.

## Como executar

Dentro da pasta `a02-mini-terminal`:

    python -m minishell

## Exemplo de uso

    tony@mini:~$ ir @projetos
    tony@mini:~/projetos$ arvore -n 1
    ~/projetos/
    ├── a01-backup-incremental/
    ├── a02-mini-terminal/
    └── README.md

    2 pastas, 1 arquivo
    tony@mini:~/projetos$ criarpasta testes && ir testes && criar "minhas notas.txt"
    tony@mini:~/projetos/testes$ listar -d > lista.txt
    tony@mini:~/projetos/testes$ apagar "minhas notas.txt"
    Mover o arquivo "minhas notas.txt" para a lixeira? [s/N] s
    "minhas notas.txt" foi para a lixeira (item 1).
    tony@mini:~/projetos/testes$ recuperar 1
    Recuperado em ~/projetos/testes/minhas notas.txt
    tony@mini:~/projetos/testes$ apelido testar "pytest -q"
    Apelido criado: testar = pytest -q
    tony@mini:~/projetos/testes$ voltar
    ~/projetos
    tony@mini:~/projetos$ sair
    Até mais!

## Comandos

**Navegação**

| Comando | O que faz |
|---|---|
| `onde` | mostra a pasta atual |
| `ir PASTA` | entra na pasta (`ir ..`, `ir ~`, `ir @favorito`) |
| `voltar` | volta para a pasta anterior |
| `marcar [NOME]` | marca a pasta atual como `@NOME` ou lista os favoritos |
| `desmarcar NOME` | remove um favorito |
| `arvore [PASTA] [-n N]` | mostra a árvore de pastas, até N níveis |
| `buscar NOME [PASTA]` | procura arquivos e pastas pelo nome |

**Arquivos**

| Comando | O que faz |
|---|---|
| `listar [-d] [PASTA]` | lista a pasta; `-d` mostra tamanho e data |
| `ler ARQUIVO` | mostra o conteúdo de arquivos de texto |
| `criar ARQUIVO` | cria arquivos vazios |
| `criarpasta PASTA` | cria pastas, com as intermediárias |
| `copiar ORIGEM DESTINO` | copia arquivos e pastas |
| `mover ORIGEM DESTINO` | move ou renomeia |
| `apagar [-r] ITEM` | move para a lixeira, pedindo confirmação |
| `lixeira` | mostra o que está na lixeira |
| `recuperar NUMERO` | traz um item da lixeira de volta |
| `esvaziar` | apaga de vez o que está na lixeira |
| `info ITEM` | caminho, tipo, tamanho e datas |
| `hash ARQUIVO [md5\|sha1]` | calcula o hash (SHA-256 por padrão) |
| `procurar TEXTO [PASTA]` | procura um texto dentro dos arquivos |
| `tamanho [PASTA]` | espaço ocupado por cada item, com barras |

**Terminal**

| Comando | O que faz |
|---|---|
| `historico [N]` | mostra os comandos digitados |
| `!!` e `!N` | repetem o último comando ou o de número N |
| `apelido NOME "COMANDO"` | cria um atalho pessoal (`-r` remove) |
| `ajuda [COMANDO]` | lista os comandos ou explica um deles |
| `limpar` | limpa a tela |
| `sair` | encerra o terminal |

**Na linha de comando**

| Recurso | Exemplo |
|---|---|
| Aspas para nomes com espaço | `ler "meu arquivo.txt"` |
| `&&` roda o próximo só se o anterior der certo | `criarpasta x && ir x` |
| `>` grava a saída em um arquivo | `listar -d > lista.txt` |
| `>>` acrescenta no fim do arquivo | `onde >> registro.txt` |
| `@favorito` em qualquer caminho | `ler @projetos/README.md` |

Comandos com acento também funcionam sem ele: `arvore` e `árvore`,
`historico` e `histórico`. Qualquer comando que não esteja na lista,
como `git status` ou `python script.py`, é executado pelo sistema, na
pasta atual do terminal.

## Como funciona

**Registro de comandos.** Cada comando é uma função marcada com o
decorador `@comando("nome")`, que a coloca num dicionário. O laço
principal só consulta esse dicionário, então criar um comando novo é
escrever uma função, sem mexer no laço. A docstring da função vira o
texto do `ajuda`.

**Sessão.** A pasta atual fica guardada num objeto de sessão, em vez de
mudar a pasta do processo com `os.chdir`. Os programas do sistema
recebem essa pasta pelo `cwd` do `subprocess`.

**Leitura da linha.** A linha passa por etapas: troca de `!!` e `!N`
pelo comando do histórico, separação nos `&&`, troca dos apelidos,
separação do `>` e divisão em partes com o `shlex`, respeitando as
aspas. `&&` e `>` dentro de aspas fazem parte do texto. O `shlex` foi
configurado para manter as barras invertidas, para que caminhos do
Windows como `C:\Users` funcionem.

**Redirecionamento.** Para comandos internos, a saída é desviada com
`contextlib.redirect_stdout`. Para programas do sistema, o arquivo é
passado como `stdout` do `subprocess`. As mensagens de erro continuam
na tela.

**Lixeira.** O `apagar` não apaga de verdade: ele move o item para a
lixeira do terminal e guarda num índice de onde ele saiu. O
`recuperar` devolve o item ao lugar original, sem sobrescrever nada que
esteja lá, e só o `esvaziar` apaga de vez. Tudo isso pede confirmação,
e só "s" ou "sim" contam como sim.

**Erros.** Nenhum erro derruba o terminal: pasta inexistente, falta de
permissão, aspas sem fechar e até erros inesperados viram uma mensagem,
e o terminal continua. Ctrl+C cancela a linha ou o comando atual.

**Dados.** O histórico, os favoritos, os apelidos e a lixeira ficam na
pasta `.mini`, dentro da pasta do usuário.

## Estrutura

    a02-mini-terminal/
      minishell/
        __main__.py        permite rodar com python -m minishell
        shell.py           laço principal, histórico, && e >
        linha.py           análise da linha digitada
        registro.py        decorador @comando e dicionário de comandos
        sessao.py          pasta atual, caminhos, favoritos e apelidos
        lixeira.py         lixeira com índice em JSON
        formatacao.py      tamanhos e datas em dd/mm/aaaa
        comandos/
          navegacao.py     onde, ir, voltar, marcar, arvore, buscar
          arquivos.py      listar, ler, copiar, apagar, lixeira...
          sistema.py       ajuda, historico, apelido, tamanho...
      tests/               testes com pytest, em pastas temporárias

## Testes

    pip install -r requirements-dev.txt
    pytest

São 118 testes, cobrindo cada comando interno, a lixeira, o histórico,
os favoritos, os apelidos, o `&&`, o `>` e o tratamento de erros.

## O que aprendi

- Usar decoradores para registrar funções num dicionário, deixando o
  programa aberto a comandos novos sem mexer no laço principal.
- Separar o estado (a sessão) das funções que o usam, o que deixou cada
  comando fácil de testar isoladamente.
- Interpretar uma linha de comando em etapas: aspas com `shlex`,
  histórico, apelidos, `&&` e `>`, cuidando do que está entre aspas.
- Executar programas do sistema com `subprocess`, escolhendo a pasta e
  para onde vai a saída.
- Desviar a saída do `print` com `contextlib.redirect_stdout`.
- Tratar erros sem derrubar o programa e transformar cada um numa
  mensagem clara, inclusive o Ctrl+C.
- Pensar em segurança do usuário: uma lixeira com índice para desfazer
  exclusões, confirmações que só aceitam "sim" explícito e proteções
  como não deixar apagar a pasta atual.
- Escrever testes com `pytest` usando `tmp_path`, `capsys`, `capfd` e
  `monkeypatch`, inclusive simulando as respostas do usuário.

## Próximos passos

- Encadear a saída de um comando na entrada do outro com `|`.
- Completar nomes de arquivos com a tecla Tab.
- Cores no prompt e no `listar`, diferenciando pastas e arquivos.
