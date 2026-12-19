# B06 · Sistema de RH com POO

Sistema de recursos humanos que roda no terminal, feito para praticar **orientação a objetos em Python** aos poucos, um conceito de cada vez. Cada pessoa entra com matrícula e senha e vê um menu diferente, conforme o papel dela na empresa. Os dados são salvos em JSON, e cada mudança fica registrada com o momento exato e o autor.

**Situação:** concluído. As 4 fases estão prontas: pessoas e organização, férias e ponto, folha de pagamento, e desempenho e recrutamento. Depois disso, a folha ganhou FGTS, férias, 13º salário e horas extras. Por fim, a interface do terminal ganhou cores, molduras e menus em grupos, e a empresa de exemplo passou a ter 30 pessoas e um ano de dados. Por último, vieram os documentos: holerite e declaração de vínculo em PDF, relatórios no Excel com gráfico e um painel completo da empresa numa planilha só. Para fechar, o sistema ganhou a rescisão com o termo em PDF, a admissão de várias pessoas por planilha e os backups. São 1.013 testes automatizados.

## O que o sistema faz

| Quem | O que pode fazer |
|---|---|
| Qualquer funcionário | Bater ponto, ver o banco de horas, pedir e cancelar férias, enviar atestado, ver os avisos do dia, ver os próprios holerites, benefícios, avaliações, metas e treinamentos, ver as vagas abertas, candidatar-se e acompanhar as candidaturas, estimar o salário líquido, ver os próprios dados e o histórico, atualizar e-mail e telefone, trocar a senha, baixar o holerite em PDF e gerar a própria declaração de vínculo. |
| Gestor | Tudo o que o funcionário faz, e, no menu "Minha equipe", ver a equipe do setor que gerencia, aprovar ou recusar as férias dela, justificar faltas, avaliar o desempenho, definir e concluir metas e pedir vagas para o setor. |
| Analista de RH | Admitir (uma pessoa ou várias, de uma planilha), desligar com o cálculo da rescisão, transferir de setor, pedir reajuste ou mudança de cargo, alterar o vínculo (CLT, estágio ou PJ), informar dependentes, conceder e retirar benefícios, gerar a folha do mês e marcar como paga, validar atestados, registrar afastamentos, lançar batidas esquecidas, redefinir senha, cadastrar setores e cargos, consultar o registro de mudanças, registrar treinamentos, ver o desempenho de qualquer pessoa, conduzir o recrutamento (abrir vagas, cadastrar candidatos, mover as etapas e contratar), tirar relatórios em Excel ou CSV, gerar o painel da empresa no Excel, imprimir os holerites de uma folha num PDF só e emitir declarações de vínculo e termos de rescisão. |
| Gerente de RH | Tudo o que o analista faz, e promover a gestor, definir o gestor de um setor, mudar faixas salariais, decidir as férias de quem não tem gestor, aprovar a folha, decidir os pedidos de reajuste, aplicar o reajuste coletivo, promover alguém a gestor ou a analista de RH, e avaliar e definir metas para os gestores e para quem está num setor sem gestor. Também faz e restaura backups dos dados. |

Algumas regras que o sistema garante:

- CPF, e-mail e telefone são validados antes de serem guardados. O CPF é conferido pelos dígitos verificadores.
- O salário precisa estar dentro da faixa do cargo, e uma faixa nova só é aceita se o salário de todos os funcionários ativos daquele cargo couber nela.
- Desligar não apaga ninguém: o funcionário fica inativo, e os dados e o histórico continuam guardados.
- O desligamento calcula a rescisão conforme o motivo (sem justa causa, pedido de demissão, justa causa ou acordo do art. 484-A): saldo do mês, aviso prévio indenizado (30 dias mais 3 por ano, até 90, e metade no acordo), férias vencidas (em dobro, se passaram do prazo) e proporcionais com o terço, 13º proporcional menos a 1ª parcela já paga, e a multa de 40% (ou 20%) do FGTS. O aviso indenizado conta para as férias e o 13º. Férias e aviso indenizados não pagam INSS nem IRRF. O RH vê a prévia antes de confirmar, e o termo sai em PDF.
- A planilha de admissão (xlsx ou CSV) é conferida inteira antes de qualquer admissão: CPF, cargo, setor, faixa salarial, datas, vínculo, e-mail, telefone e CPF repetido. As linhas com problema aparecem com todos os motivos e ficam de fora. O modelo da planilha vem com os cargos e os setores da empresa.
- Na primeira entrada de cada dia, o sistema guarda uma cópia dos dados em `dados/backups/` (ficam as 15 mais recentes). Restaurar um backup guarda antes o estado de agora, para dar para desfazer.
- Toda mudança fica registrada com a data do fato, o momento do registro e a matrícula de quem fez. A senha nunca aparece no registro, e na troca de contato só entra o nome do campo que mudou.
- As senhas são guardadas só como hash PBKDF2 com sal, nunca em texto.
- As férias seguem a CLT: 30 dias a cada 12 meses, divididos em até 3 partes (uma com pelo menos 14 dias, as outras com pelo menos 5), sem começar na sexta nem no sábado. As faltas sem justificativa diminuem os dias, pela tabela do art. 130.
- O ponto alterna entrada e saída sozinho. Dias de férias, afastamento e falta justificada não cobram jornada nem viram falta.
- O atestado guarda só as datas e o arquivo, sem o diagnóstico, porque é um dado de saúde (dado sensível pela LGPD).
- A cada entrada no sistema, rotinas automáticas conferem tudo e geram avisos: férias vencidas ou a vencer, ponto em aberto, férias sem decisão, atestados pendentes e faltas. Cada papel vê só os avisos que lhe cabem.
- A folha calcula o INSS e o IRRF pelas tabelas de 2026 (Portaria Interministerial MPS/MF nº 13/2026 e Lei 15.270/2025), com dependentes, salário proporcional a quem entrou ou saiu no meio do mês e desconto das faltas sem justificativa. Estágio só paga IRRF, e PJ não tem desconto.
- O FGTS (8%, só para CLT) aparece no holerite como encargo da empresa: entra no custo da folha, mas não muda o líquido.
- As férias aprovadas são pagas, com o terço constitucional, na folha do mês em que começam (CLT, art. 145). Os dias de férias saem do salário dos meses em que caem, porque já foram pagos. O estagiário tem recesso remunerado, sem o terço.
- O 13º salário tem duas folhas próprias: a 1ª parcela, em novembro, é metade do 13º, sem descontos; a 2ª, em dezembro, tem INSS e IRRF calculados sobre o 13º inteiro, separados do salário, e desconta o adiantamento. Conta um mês para cada mês com 15 dias ou mais de trabalho. Estágio e PJ não têm 13º.
- O RH pode transformar horas do banco em pagamento: cada hora vale o salário dividido por 220, mais 50%. As horas pagas saem do banco.
- Se ainda não existe a tabela de INSS e IRRF do ano (no começo de janeiro, antes da portaria), dá para gerar uma folha provisória com as tabelas do ano anterior, só para conferir. Ela não pode ser aprovada.
- Quem gera a folha não pode aprová-la, e a gerente de RH é avisada antes de gerar uma. Depois de aprovada, ela não muda mais, e cada holerite guarda uma fotografia do mês: nome, cargo e valores daquele momento.
- O vale-transporte custa à pessoa no máximo 6% do salário, e nunca mais do que o valor do vale (Lei 7.418/1985). Os benefícios são descontados depois do INSS e do IRRF.
- Salário e cargo só mudam por pedido do analista aprovado pela gerente, e quem pediu não decide. O reajuste coletivo vale para os ativos CLT e é tudo ou nada: se alguém sair da faixa do cargo, ninguém é reajustado.
- A avaliação de desempenho vai de 1 a 5, uma vez por ano, e só depois dos 90 dias de experiência. As notas 1, 2 e 5 precisam de um comentário que as justifique. Quem avalia é o gestor do setor; os gestores e quem está num setor sem gestor são avaliados pela gerente de RH.
- Uma meta tem prazo e termina atingida ou não atingida, uma vez só. Meta com o prazo vencido e sem conclusão gera aviso.
- Durante uma semana, ou até abrir os avisos, a pessoa vê as novidades dela: meta nova, meta concluída, avaliação recebida e mudança de etapa numa candidatura. Essas novidades só a própria pessoa vê.
- Uma vaga é pedida pelo gestor e aberta pelo RH. A seleção segue as etapas inscrita, triagem, entrevista e aprovada, sem pular nenhuma, e reprovar exige o motivo, que é o retorno para a pessoa. Vaga interna só aceita funcionários.
- Só quem foi aprovado pode ser contratado. Quem vem de fora é admitido; um funcionário muda de setor, e o novo cargo e salário viram um pedido de reajuste para a gerente aprovar. A vaga fecha, e as outras candidaturas são encerradas.
- Os relatórios são calculados na hora e podem ser exportados para CSV, que abre direto no Excel e no LibreOffice, com acentos e números em formato brasileiro.

## Como rodar

É preciso ter o Python 3.10 ou mais novo. O sistema em si só usa a biblioteca padrão; os PDFs e as planilhas usam o `reportlab` e o `openpyxl`. Da pasta deste projeto, crie um ambiente virtual, instale as bibliotecas e rode:

```
python -m venv .venv
source .venv/bin/activate          # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m interface
```

Sem as bibliotecas, o sistema funciona igual, e só as opções de PDF e Excel avisam o que falta instalar.

Na primeira vez, escolha **1** para usar a empresa de exemplo. No primeiro acesso de cada matrícula, a pessoa cria a própria senha.

A empresa de exemplo é a Cariri Tecnologia Ltda, com 30 pessoas em seis setores (RH, Financeiro, TI, Vendas, Marketing e Suporte) e um ano de uso: as folhas de janeiro até o mês passado já pagas, a 1ª parcela do 13º, três semanas de ponto, avaliações do ano passado e deste, metas, treinamentos, benefícios, afastamentos, reajustes e seis vagas em situações diferentes. Assim, os relatórios já mostram números de verdade. Algumas matrículas para começar:

| Matrícula | Quem é |
|---|---|
| 1 | Carla Lima, gerente de RH (aprova folhas, férias e reajustes) |
| 2 | Davi Melo, analista de RH (admite, gera a folha, abre vagas) |
| 4 | Ana Souza, gestora do setor de TI (tem pedidos de férias da equipe para decidir e avaliações pendentes) |
| 20 | Vanessa Queiroz, gestora do Marketing (tem uma vaga em seleção, com uma candidata aprovada esperando a contratação) |
| 24 | Caio Nogueira, gestor do Suporte (pediu a vaga que já foi preenchida pelo Gabriel, matrícula 30) |
| 5, 15 | Elias Nunes e Otávio Lins, prestadores de serviço (PJ) |
| 14, 23 | Nicolas Ferraz e Bianca Sales, estagiários |
| 3, 6, 8, 12 | Funcionários comuns. A Helena (8) tem um pedido de reajuste esperando a gerente e um atestado esperando o RH, e a Fernanda (6) concorre à vaga interna de coordenadora. |
| 7, 19, 28 | Gustavo Prado, Tiago Barros e Hugo Siqueira, desligados (não conseguem entrar) |

O menu principal da gerente de RH, com as opções em grupos (no terminal, os títulos, os números e os avisos aparecem coloridos):

```
 ■ SISTEMA DE RH                    Cariri Tecnologia Ltda    qui 17/12/2026
════════════════════════════════════════════════════════════════════════════
  Carla Lima, Gerente de RH
────────────────────────────────────────────────────────────────────────────
     1  Avisos (12)

  PESSOAS
     2  Funcionários
     3  Ponto e afastamentos
     4  Desempenho
     5  Recrutamento

  REMUNERAÇÃO
     6  Salários e benefícios
     7  Folha de pagamento

  EMPRESA
     8  Setores e cargos
     9  Relatórios
    10  Gerência

  VOCÊ
    11  Minha área (ponto, férias, holerites...)

────────────────────────────────────────────────────────────────────────────
     0  Sair
```

O menu de um funcionário, também em grupos (aqui, a gestora Ana):

```
 ■ SISTEMA DE RH                    Cariri Tecnologia Ltda    qui 17/12/2026
════════════════════════════════════════════════════════════════════════════
  Ana Souza, Gestor
────────────────────────────────────────────────────────────────────────────
    1  Avisos (6)

  DIA A DIA
    2  Bater ponto
    3  Meu ponto e banco de horas

  PEDIDOS
    4  Férias
    5  Atestados e afastamentos

  SALÁRIO E CARREIRA
    6  Salário e benefícios
    7  Desempenho e vagas

  CONTA
    8  Meus dados

  GESTÃO
    9  Minha equipe

────────────────────────────────────────────────────────────────────────────
    0  Sair
```

As folhas da empresa de exemplo foram geradas pelo Davi, aprovadas pela Carla e pagas. Para ver uma folha nova sendo aprovada, gere a do mês atual entrando como Davi e aprove entrando como Carla.

A tela se ajusta à largura da janela, e as cores funcionam no Linux, no macOS e no Windows 10 ou mais novo. Para usar sem cores, defina a variável de ambiente `NO_COLOR` (por exemplo, `NO_COLOR=1 python -m interface`). Num terminal que não mostra as molduras, o programa troca por caracteres simples.

Os dados ficam em `dados/empresa.json`, que não vai para o repositório. Os relatórios e o painel vão para `dados/relatorios/`, e os PDFs, para `dados/documentos/`; essas pastas também ficam de fora. Para começar do zero, basta apagar esse arquivo. O arquivo [`dados/exemplo/empresa.json`](dados/exemplo/empresa.json) mostra o formato salvo.

## Documentos e planilhas

| O quê | Onde fica no menu | Como é |
|---|---|---|
| Holerite em PDF | Depois de abrir um holerite (em "Meus holerites" ou em "Ver uma folha e os holerites") | Recibo de pagamento com os dados da pessoa, proventos, descontos, o líquido em destaque, o FGTS do mês e o espaço para data e assinatura. |
| Termo de rescisão | Depois de desligar alguém, ou em Funcionários > Ver a rescisão de quem saiu | O acerto completo numa página: dados do contrato, aviso prévio, verbas e descontos, líquido, FGTS e multa, e as assinaturas. |
| Modelo de admissão | Funcionários > Baixar o modelo da planilha | Planilha para preencher, com uma aba de instruções listando os cargos (com as faixas) e os setores da empresa. |
| Holerites de uma folha | Folha de pagamento > Imprimir os holerites de uma folha | Um PDF só, com um holerite por página, para imprimir de uma vez. |
| Declaração de vínculo | Meus dados > Declaração de vínculo, ou Funcionários > Emitir declaração de vínculo | O texto muda conforme o vínculo (CLT, estágio ou PJ) e para quem já saiu. O salário entra só se a pessoa quiser. Emitida pelo RH, sai com o nome de quem emitiu. |
| Relatório no Excel | Depois de ver qualquer relatório | A tabela com dinheiro em R$, porcentagem em %, datas de verdade, filtro no cabeçalho, linhas zebradas e o gráfico que combina com o relatório (barras, linha ou pizza). O CSV continua disponível. |
| Painel completo no Excel | Relatórios > Painel completo no Excel | Uma aba de resumo com os indicadores (ativos, rotatividade, custo da folha, nota média, vagas abertas) e três gráficos, mais uma aba para o cadastro, uma com todos os holerites (boa para tabela dinâmica) e uma para cada relatório, com o seu gráfico. |

Os gráficos apontam para as células da planilha: se alguém mudar um número, o gráfico muda junto. Depois de gerar qualquer arquivo, o programa mostra a pasta e pergunta se quer abri-la, para arrastar o arquivo para o Google Planilhas, um e-mail ou outro lugar.

## Quando sair a tabela de um ano novo

As tabelas ficam em `rh/folha/tabelas/`, um arquivo por ano. Quando a portaria do INSS de um ano novo sair (em geral, em janeiro), copie o arquivo do ano anterior com o nome do ano novo (por exemplo, `2027.json`) e troque os valores:

- `inss`: o limite (`ate`) e a alíquota de cada faixa, da tabela de contribuição dos empregados;
- `irrf`, `deducao_por_dependente` e `desconto_simplificado`: só mudam quando a Receita muda a tabela do IRRF;
- `reducao_irrf`: os valores da Lei 15.270/2025, que só mudam por uma lei nova;
- `fontes`: de onde cada valor saiu.

Depois, refaça as folhas provisórias do ano: elas passam a usar a tabela nova e podem ser aprovadas.

## O que o sistema simplifica

O sistema é para estudar orientação a objetos, então algumas regras da folha real ficaram de fora:

- na rescisão, as faltas não diminuem as férias proporcionais, o aviso prévio trabalhado não tem a redução de jornada, o pedido de demissão sem cumprir o aviso não é descontado, e a multa do FGTS considera só os depósitos registrados no sistema;
- o IRRF das férias calculado separado do salário do mês, e o abono pecuniário (vender 10 dias de férias);
- o descanso semanal remunerado sobre as horas extras, e a média das horas extras nas férias e no 13º;
- o INSS da empresa (a parte patronal), que depende do regime de tributação dela.

## Testes

```
pip install -r requirements.txt
python -m pytest
```

Sem o `reportlab` e o `openpyxl`, os testes de PDF e de Excel são pulados, e o resto roda normalmente.

Os testes cobrem as regras de cada classe, a gravação e a leitura do JSON (inclusive arquivos estragados e de versões antigas) e a interface, simulando o que a pessoa digita.

## Conceitos de POO, passo a passo

O projeto foi construído em etapas, e cada etapa trouxe conceitos novos.

| Etapa | Arquivos | Conceitos |
|---|---|---|
| 1. Exceções | `rh/excecoes.py` | Hierarquia de exceções com uma classe base (`ErroRH`). |
| 2. Validação | `rh/validacao.py`, `rh/formatacao.py` | Funções puras, expressões regulares, dígitos verificadores do CPF. |
| 3. Pessoa | `rh/pessoas/pessoa.py` | Classe abstrata (`ABC`, `@abstractmethod`), `@property` só de leitura e com validação, `__str__` e `__repr__`. |
| 4. Cargo e setor | `rh/organizacao/` | Encapsulamento, devolver cópias das listas internas, `__len__` e `__contains__`. |
| 5. Funcionário | `rh/pessoas/funcionario.py`, `evento_historico.py` | Herança e `super().__init__`, `@dataclass(frozen=True)`, `Enum`, composição, métodos protegidos. |
| 6. Empresa | `rh/organizacao/empresa.py` | Dicionário como índice, `@staticmethod`, `raise ... from None`, `is` contra `==`. |
| 7. Papéis | `gestor.py`, `analista_rh.py`, `gerente_rh.py` | `*args` e `**kwargs`, `@classmethod` como construtor alternativo, sobrescrita com `super()`, polimorfismo, herança em cadeia. |
| 8. Interface | `interface/` | Funções como valores, `lambda`, `try/except/else`, operador `:=`, testes com `monkeypatch` e `capsys`. |
| 9. Armazenamento | `rh/armazenamento/`, `rh/senha.py` | Serialização em JSON, gravação segura com arquivo temporário, hash de senha com sal, versões de arquivo. |
| 10. Auditoria | `evento_historico.py`, `empresa.py` | `field(default_factory=...)`, datas com fuso, parâmetros só por nome (`*`). |
| 11. Regras de férias | `rh/solicitacao.py`, `rh/ferias/` | Classe base para reaproveitar comportamento, máquina de estados com dicionário, calcular em vez de guardar, `next()` com valor padrão. |
| 12. Férias nas pessoas | `funcionario.py`, `gestor.py`, `gerente_rh.py` | Duck typing, tuplas e desempacotamento, list comprehension com dois `for`. |
| 13. Ponto | `rh/ponto/banco_de_horas.py` | Passar uma função para outra classe, um método como valor, fatias com passo e `zip`, `sum` com valor inicial, `divmod`. |
| 14. Atestados e afastamentos | `rh/ponto/atestado.py`, `afastamento.py` | `__post_init__` em dataclass, ligações entre objetos no JSON, `**` para juntar dicionários. |
| 15. Rotinas | `rh/rotinas/` | Uma tupla de métodos percorrida em laço, ordenação por chave composta, alertas filtrados por papel. |
| 16. Vínculos e tabelas fiscais | `rh/folha/vinculo.py`, `tabela_progressiva.py`, `tabelas_fiscais.py` | Padrão Strategy (composição no lugar de herança), atributos de classe, `__eq__`, tabelas em JSON lidas por `@classmethod`, `Decimal` e arredondamento `ROUND_HALF_UP`. |
| 17. Folha e holerites | `rh/folha/` | `@dataclass(order=True)` para ordenar meses, objeto como fotografia de um momento, `defaultdict`, máquina de estados da folha, segregação de funções. |
| 18. Benefícios | `rh/beneficios/` | Classe abstrata com cálculos diferentes nas filhas, polimorfismo na calculadora, `min()` para aplicar um teto. |
| 19. Reajustes | `rh/folha/reajuste.py`, `analista_rh.py`, `gerente_rh.py` | Reaproveitar a `Solicitacao` por herança, guardar a matrícula em vez do objeto, operação tudo ou nada (conferir todos antes de mudar algum). |
| 20. Relatórios | `rh/relatorios/`, `rh/armazenamento/csv_relatorio.py` | `Counter`, `statistics.mean` e `median`, `zip(*linhas)` para virar linhas em colunas, dicionário de funções no lugar de `if/elif`, closures, módulo `csv` com `utf-8-sig`, `unicodedata` para tirar acentos. |
| 21. Desempenho | `rh/desempenho/`, `rh/pessoas/lider.py` | `IntEnum`, `object.__setattr__` no `__post_init__` de um dataclass frozen, mixin e herança múltipla (`__mro__`), operador `:=` dentro de list comprehension. |
| 22. Recrutamento | `rh/recrutamento/`, `rh/pessoas/candidato.py` | Polimorfismo pela classe mãe (a candidatura aceita qualquer `Pessoa`), duas máquinas de estados (vaga e etapas), composição (a vaga guarda as candidaturas), reaproveitar um fluxo existente (a contratação interna vira pedido de reajuste), `frozenset`. |
| 23. Revisão final | `funcionario.py`, `gerente_rh.py`, `interface/` | `@classmethod` herdado que cria a classe certa (`cls`), `getattr` e `setattr`, Princípio da Substituição de Liskov, menus agrupados em submenus. |
| 24. Complementos da folha | `rh/folha/`, `rh/ponto/horas_extras.py`, `rh/texto.py` | Atributos de classe como regras de cada vínculo, um Enum para os tipos de folha, tupla como chave de dicionário, operações de conjunto (`\|=` e `&=`), uma função passada como parâmetro para reaproveitar uma tela. |
| 25. Interface do terminal | `interface/tela.py`, `interface/estilo.py`, `interface/menu.py` | Códigos ANSI de cor, `*args` com nomes de estilo, expressão regular para medir texto colorido, `textwrap`, `shutil.get_terminal_size`, menus com seções (dois tipos de item numa lista) e uma pilha para o caminho até o menu atual. |
| 26. Empresa de exemplo completa | `interface/exemplo.py` | Dados em listas de tuplas (uma linha por pessoa), desempacotar a tupla no `for`, parâmetro com valor padrão para escolher entre duas versões (a completa, para usar, e a pequena, para os testes), funções internas com `def` dentro de `def`. |
| 27. Documentos e planilhas | `rh/exportacao/`, `interface/documentos.py` | Bibliotecas de fora (`reportlab`, `openpyxl`) e o `requirements.txt`, importar só na hora de usar e tratar o `ModuleNotFoundError`, `functools.partial`, um dicionário de configurações (qual gráfico cada relatório ganha), `xml.sax.saxutils.escape`, `pytest.importorskip`. |
| 28. Rescisão, importação e backup | `rh/folha/rescisao.py`, `rh/importacao/`, `rh/armazenamento/backup.py` | `dataclasses.replace` para completar um objeto imutável, prévia sem efeito colateral antes da ação, `csv.Sniffer`, `urllib.parse` para o caminho arrastado do VS Code, `shutil.copy2`, `subprocess.Popen` e `os.startfile` para abrir a pasta, uma exceção que não é erro (`DadosRestaurados`) para voltar ao início. |

## Estrutura

```
b06-sistema-de-RH/
├── rh/                 regras do sistema (não sabem nada de terminal nem de JSON)
│   ├── pessoas/        Pessoa, Funcionario, Candidato, Gestor, AnalistaRH, GerenteRH, Lider, histórico
│   ├── organizacao/    Empresa, Setor, Cargo
│   ├── ferias/         períodos aquisitivos, pedidos e controle de férias
│   ├── ponto/          batidas, banco de horas, atestados e afastamentos
│   ├── rotinas/        o agendador e os alertas
│   ├── folha/          vínculos, tabelas fiscais, holerites, folha e reajustes
│   ├── beneficios/     vale-transporte e benefícios de valor fixo
│   ├── desempenho/     avaliações, metas e treinamentos
│   ├── recrutamento/   vagas, candidaturas e etapas da seleção
│   ├── relatorios/     os relatórios do RH
│   ├── armazenamento/  salvar e carregar em JSON, exportar CSV
│   ├── exportacao/     holerite, declaração e rescisão em PDF, relatórios e painel no Excel
│   ├── importacao/     admitir várias pessoas a partir de uma planilha
│   ├── excecoes.py
│   ├── validacao.py
│   ├── formatacao.py
│   ├── datas.py
│   ├── dinheiro.py     arredondamento em centavos
│   ├── solicitacao.py  a base de férias, atestados e reajustes
│   ├── texto.py        tirar acentos para as buscas
│   └── senha.py
├── interface/          menus do terminal
├── requirements.txt    bibliotecas para PDF, Excel e testes
├── testes/             um arquivo de teste para cada módulo
├── dados/              dados salvos (só o exemplo vai para o repositório)
└── docs/               diagramas UML
```

## Diagramas

A documentação completa, com a notação usada e as decisões de projeto, está em [`docs/`](docs/README.md).

Classes da fase 1 (pessoas e organização):

![Classes de pessoas e organização](docs/classes/classes_pessoas.svg)

Classes da fase 2 (férias, ponto e afastamentos):

![Classes de férias, ponto e afastamentos](docs/classes/classes_ferias_ponto.svg)

Classes da fase 3 (folha, benefícios, reajustes e relatórios):

![Classes da folha, benefícios e reajustes](docs/classes/classes_folha.svg)

Classes da fase 4 (desempenho e recrutamento):

![Classes de desempenho e recrutamento](docs/classes/classes_desempenho_recrutamento.svg)

Os casos de uso planejados para o sistema inteiro:

| Diagrama | O que mostra |
|---|---|
| [Atores](docs/casos-de-uso/atores.svg) | Quem usa o sistema. |
| [Funcionário e gestor](docs/casos-de-uso/casos_funcionario_gestor.svg) | Autoatendimento e gestão da equipe. |
| [Administração e folha](docs/casos-de-uso/casos_administracao.svg) | Administração de pessoal, folha e rotinas automáticas. |
| [Recrutamento](docs/casos-de-uso/casos_recrutamento.svg) | O processo seletivo. |

## Fases

| Fase | Conteúdo | Situação |
|---|---|---|
| 1 | Pessoas, setores, cargos, papéis, armazenamento em JSON, senha e auditoria | ✅ Concluída |
| 2 | Férias, ponto, banco de horas, atestados, afastamentos e rotinas automáticas | ✅ Concluída |
| 3 | Folha de pagamento, benefícios, reajustes e relatórios | ✅ Concluída |
| 4 | Avaliação de desempenho e recrutamento | ✅ Concluída |
| Revisão final | Interface do terminal, documentação e diagramas | ✅ Concluída |
| Complementos | FGTS, férias e 13º na folha, horas extras, avisos lidos e busca pelo nome | ✅ Concluída |
| Interface | Tela de abertura, cores, molduras, menus em grupos e tabelas que se ajustam à janela | ✅ Concluída |
| Dados de exemplo | 30 pessoas, seis setores e um ano de folhas, avaliações, metas e vagas | ✅ Concluída |
| Documentos | Holerite e declaração em PDF, relatórios e painel no Excel com gráficos | ✅ Concluída |
| Final | Rescisão com termo em PDF, admissão por planilha, backups e diagramas atualizados | ✅ Concluída |
