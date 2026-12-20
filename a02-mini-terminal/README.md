# A02 · Mini terminal em Python

Um terminal feito em Python, com comandos em português, histórico salvo
entre sessões, pastas favoritas e execução de programas do sistema. Usa
apenas a biblioteca padrão do Python.

> Projeto em andamento.

## Como executar

Dentro da pasta `a02-mini-terminal`:

    python -m minishell

## Comandos prontos

| Comando | O que faz |
|---|---|
| `onde` | mostra a pasta atual |
| `ir PASTA` | entra na pasta (`ir ..`, `ir ~`, `ir @favorito`) |
| `voltar` | volta para a pasta anterior |
| `marcar [NOME]` | marca a pasta atual como `@NOME` ou lista os favoritos |
| `desmarcar NOME` | remove um favorito |
| `arvore [PASTA] [-n N]` | mostra a árvore de pastas, até N níveis |
| `buscar NOME [PASTA]` | procura arquivos e pastas pelo nome |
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
| `historico [N]` | mostra os comandos digitados |
| `!!` e `!N` | repetem o último comando ou o de número N |
| `ajuda [COMANDO]` | lista os comandos ou explica um deles |
| `limpar` | limpa a tela |
| `sair` | encerra o terminal |

Comandos com acento também funcionam sem ele: `arvore` e `árvore`,
`historico` e `histórico`. Nomes com espaço vão entre aspas:
`ir "minha pasta"`. Qualquer comando que não esteja na lista é
executado pelo sistema, na pasta atual do terminal.

## Como funciona

**Registro de comandos.** Cada comando é uma função marcada com o
decorador `@comando("nome")`, que a coloca num dicionário. O laço
principal só consulta esse dicionário, então criar um comando novo é
escrever uma função, sem mexer no laço. A docstring da função vira o
texto do `ajuda`.

**Sessão.** A pasta atual fica guardada num objeto de sessão, em vez de
mudar a pasta do processo com `os.chdir`. Os programas do sistema
recebem essa pasta pelo `cwd` do `subprocess`.

**Erros.** Nenhum erro derruba o terminal: pasta inexistente, falta de
permissão, aspas sem fechar e até erros inesperados viram uma mensagem,
e o terminal continua. Ctrl+C cancela a linha ou o comando atual.

**Lixeira.** O `apagar` não apaga de verdade: ele move o item para a
lixeira do terminal e guarda num índice de onde ele saiu. O
`recuperar` devolve o item ao lugar original, sem sobrescrever nada que
esteja lá, e só o `esvaziar` apaga de vez. Tudo isso pede confirmação,
e só "s" ou "sim" contam como sim.

**Dados.** O histórico, os favoritos e a lixeira ficam na pasta
`.mini`, dentro da pasta do usuário.

## Testes

    pip install -r requirements-dev.txt
    pytest
