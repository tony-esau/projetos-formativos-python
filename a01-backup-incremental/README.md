# A01 · Backup incremental com verificação por hash

Ferramenta de linha de comando que faz backup de uma pasta copiando só
os arquivos que mudaram desde o último backup, guarda cada versão e
consegue restaurar qualquer uma delas. Usa apenas a biblioteca padrão
do Python.

> Projeto em andamento.

## Como vai funcionar

    python -m backup executar ORIGEM DESTINO
    python -m backup listar DESTINO
    python -m backup restaurar DESTINO VERSAO PASTA_SAIDA

## Como funciona

**Hash.** Cada arquivo é identificado pelo seu hash SHA-256, calculado
lendo o arquivo em blocos de 64 KB. Assim, arquivos grandes não são
carregados inteiros na memória. Se o hash mudou, o arquivo mudou.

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

**Restauração.** O manifesto da versão escolhida diz onde está cada
arquivo. Cada um é copiado da versão em que foi guardado e, depois de
copiado, tem o hash conferido. Se o hash não bater, o programa avisa
que o arquivo está corrompido no backup.

## Testes

    pip install -r requirements-dev.txt
    pytest
