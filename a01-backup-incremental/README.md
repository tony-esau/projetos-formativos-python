# A01 · Backup incremental com verificação por hash

Ferramenta de linha de comando que faz backup de uma pasta copiando só
os arquivos que mudaram desde o último backup, guarda cada versão e
consegue restaurar qualquer uma delas. Usa apenas a biblioteca padrão
do Python.

## Como executar

Dentro da pasta `a01-backup-incremental`:

    python -m backup executar ORIGEM DESTINO [--compactar]
    python -m backup listar DESTINO
    python -m backup restaurar DESTINO VERSAO PASTA_SAIDA

No lugar de `VERSAO`, use o nome da pasta da versão
(`AAAA-MM-DD_HHMMSS`) ou `ultima` para a mais recente. A ajuda de cada
subcomando aparece com `python -m backup COMANDO --help`.

## Exemplo

    > python -m backup executar Documentos D:\backup
    Backup concluído: versão 2026-12-20_093115
      Copiados:    2 arquivos (8 B)
      Inalterados: 0
      Removidos:   0

    > python -m backup executar Documentos D:\backup
    Nada mudou desde o último backup. Nenhuma versão criada.

    > python -m backup listar D:\backup
    Versões em D:\backup:
      2026-12-20_093115  20/12/2026 09:31:15  2 arquivos, 2 copiados (8 B), 0 removidos
      2026-12-20_093116  20/12/2026 09:31:16  2 arquivos, 1 copiado (5 B), 0 removidos

    > python -m backup restaurar D:\backup ultima Restaurado
    Versão 2026-12-20_093116 restaurada em Restaurado: 2 arquivos.

## Ignorando arquivos

Crie um `.backupignore` na pasta de origem, com um padrão por linha:

    # arquivos temporários
    *.tmp
    # pastas inteiras
    .venv/
    __pycache__/
    # um caminho específico
    docs/rascunhos/*

- Padrão terminado em `/` vale para pastas com aquele nome, em qualquer
  lugar.
- Padrão com `/` no meio é comparado com o caminho inteiro, a partir da
  origem.
- Os demais são comparados com o nome do arquivo, em qualquer pasta.
- Linhas vazias e linhas começando com `#` são ignoradas.

## Compactação

Com `--compactar`, além da pasta da versão, o programa gera no destino
um `AAAA-MM-DD_HHMMSS.zip` com o estado **completo** da origem naquele
momento (não só os arquivos copiados na versão) e o manifesto. Esse
.zip pode ser aberto em qualquer computador, sem depender das outras
versões.

## Log

Cada execução e cada restauração ficam registradas em `backup.log`,
dentro do destino: início, quantos arquivos foram copiados, arquivos
que não puderam ser lidos e erros.

## Como funciona

**Hash.** Cada arquivo é identificado pelo seu hash SHA-256, calculado
lendo o arquivo em blocos de 64 KB. Assim, arquivos grandes não são
carregados inteiros na memória: um arquivo de 1 GB é processado usando
cerca de 20 MB. Se o hash mudou, o arquivo mudou.

**Manifesto.** Cada versão tem um `manifesto.json` com o retrato
completo da origem naquele momento: todos os arquivos que existiam, com
hash, tamanho, data de modificação e a versão em que o conteúdo está
guardado. Arquivos que não mudaram continuam apontando para a versão
antiga, então não são copiados de novo. Os arquivos removidos ficam
registrados numa lista à parte.

**Backup.** A cada execução, o retrato atual da origem é comparado com
o último manifesto. Só os arquivos novos ou alterados são copiados para
uma pasta nova, com nome no formato `AAAA-MM-DD_HHMMSS`. Se nada mudou,
nenhuma versão é criada. O manifesto é gravado por último: se o backup
for interrompido, a pasta fica sem manifesto e não conta como versão.

**Arquivos que não podem ser lidos.** Um arquivo sem permissão de
leitura, ou bloqueado por outro programa, não interrompe o backup: ele
é avisado na tela e registrado no log. Se ele já tinha uma cópia numa
versão anterior, continua apontando para ela, em vez de ser tratado
como removido.

**Arquivos renomeados ou movidos.** Se um arquivo some de um caminho e
aparece em outro com o mesmo hash, ele é registrado como renomeado, e
não como removido mais um novo. O conteúdo não é copiado de novo: no
manifesto, o campo `guardado_como` diz com qual caminho ele continua
guardado na versão antiga. Renomear uma pasta inteira de fotos, por
exemplo, gera uma versão sem nenhuma cópia.

**Restauração.** O manifesto da versão escolhida diz onde está cada
arquivo. Cada um é copiado da versão em que foi guardado e, depois de
copiado, tem o hash conferido. Se o hash não bater, o programa avisa
que o arquivo está corrompido no backup.

## Testes

    pip install -r requirements-dev.txt
    pytest

Os testes cobrem o cálculo do hash, a comparação de manifestos, o
backup inicial, a execução sem mudanças, alteração, remoção,
restauração de cada versão com conferência dos hashes, o
`.backupignore`, a detecção de renomeações, a compactação, o log e a
linha de comando.

## O que aprendi

- ...

## Próximos passos

- Aproveitar também arquivos duplicados: um arquivo novo com o mesmo
  hash de outro que já está no backup poderia apontar para a cópia
  existente, em vez de ser copiado de novo.
