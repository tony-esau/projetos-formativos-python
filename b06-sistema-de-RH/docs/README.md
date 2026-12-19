# Documentação do sistema de RH

Diagramas UML do sistema: primeiro **o que** o sistema faz (casos de uso), depois **como** o código é organizado (classes).

## Casos de uso

| Diagrama | O que mostra |
|---|---|
| [Atores](casos-de-uso/atores.svg) | Quem usa o sistema e a hierarquia entre os atores. |
| [Funcionário e gestor](casos-de-uso/casos_funcionario_gestor.svg) | Autoatendimento do funcionário e gestão da equipe. |
| [Administração e folha](casos-de-uso/casos_administracao.svg) | Administração de pessoal (com rescisão e importação por planilha), folha, relatórios e documentos, aprovações e backups da gerência, e rotinas automáticas. |
| [Recrutamento](casos-de-uso/casos_recrutamento.svg) | O processo seletivo, de fora e interno. |

![Atores](casos-de-uso/atores.svg)

## Classes

Comece pela visão geral: ela mostra os pacotes do código e como eles dependem uns dos outros. Os outros diagramas detalham cada parte.

| Diagrama | Pacotes |
|---|---|
| [Visão geral](classes/classes_visao_geral.svg) | Todos, só com o nome das classes (inclui `rh.exportacao` e `rh.importacao`) |
| [Pessoas e organização](classes/classes_pessoas.svg) | `rh.pessoas`, `rh.organizacao`, `rh.excecoes` |
| [Férias, ponto e afastamentos](classes/classes_ferias_ponto.svg) | `rh.ferias`, `rh.ponto`, `rh.rotinas` |
| [Folha, benefícios, reajustes e rescisão](classes/classes_folha.svg) | `rh.folha`, `rh.beneficios`, `rh.relatorios` |
| [Desempenho e recrutamento](classes/classes_desempenho_recrutamento.svg) | `rh.desempenho`, `rh.recrutamento` |

![Visão geral dos pacotes](classes/classes_visao_geral.svg)

## Como ler os diagramas de classes

| Notação | Significado | Em Python |
|---|---|---|
| `+ nome: str` | atributo público e o seu tipo | `self.nome` |
| `- _historico` | privado | começa com `_`, por convenção |
| `# _desligar()` | protegido: usado pela classe e por classes próximas | começa com `_`, por convenção |
| `+ buscar_por_cpf(cpf: str): Funcionario` | método, parâmetros e tipo de retorno | `def buscar_por_cpf(self, cpf: str) -> Funcionario:` |
| `{readOnly}` | só pode ser lido | `@property` sem setter |
| `{validado}` | confere o valor antes de guardar | `@property` com setter |
| nome em *itálico* | classe ou método abstrato | `ABC` e `@abstractmethod` |
| método sublinhado | método da classe, ou que não usa nem o objeto nem a classe | `@classmethod` ou `@staticmethod` |
| `«enumeration»` | lista fechada de valores | `Enum` |
| caixa tracejada | classe detalhada em outro diagrama | não se aplica |
| △ | herança | `class Gestor(Funcionario):` |
| ◆ | composição: a parte não existe sem o todo | o objeto é criado e guardado pelo dono |
| → | associação: um objeto conhece o outro | um atributo aponta para o outro objeto |
| ⇢ `«use»` | dependência: usa o outro só dentro de um método | recebe como parâmetro ou chama |

## Decisões de projeto

- **Papéis por herança.** Gestor, Analista de RH e Gerente de RH herdam de `Funcionario`. Como um objeto não muda de classe, a promoção cria um objeto novo com `Gestor.a_partir_de(funcionario)` e substitui o antigo na `Empresa`. Em sistemas maiores, papéis que mudam com o tempo costumam ser modelados por composição.
- **Vínculos por composição (padrão Strategy).** O funcionário **tem** um vínculo (CLT, estágio ou PJ), em vez de **ser** um. Assim, um gestor pode ser CLT ou PJ sem criar uma classe para cada combinação, e a folha calcula qualquer vínculo do mesmo jeito.
- **Status com regras de transição.** Solicitações de férias, atestados e reajustes só mudam de status pelos caminhos permitidos, por exemplo, uma solicitação recusada não pode ser aprovada depois.
- **Desligar não apaga.** O funcionário desligado fica com `ativo = False` e a data do desligamento, para o histórico continuar existindo.
- **Regras separadas do armazenamento.** Nenhuma classe de regra sabe que os dados vão para JSON. Isso fica em `rh.armazenamento`. Ao carregar, os objetos são recriados pelos construtores normais, então os dados do arquivo passam pelas mesmas validações.
- **Arquivo com versão.** O JSON guarda o número da versão do formato. Quando um campo novo surge, os arquivos antigos continuam sendo lidos, e o campo que faltava fica como desconhecido (`None`), sem valor inventado.
- **Trilha de auditoria.** Cada evento guarda duas datas: quando o fato vale e o momento exato em que foi registrado, com fuso. Guarda também a matrícula de quem fez a mudança. Mudanças de uma pessoa vão para o histórico dela, e mudanças de setores, cargos, faixas e gestores vão para o registro da empresa.
- **Registrar o fato, não o dado.** Na troca de contato, o registro guarda só o nome do campo que mudou, e na troca de senha, só que ela mudou. O log prova a mudança sem espalhar dados pessoais por mais lugares.
- **Uma base para tudo o que é pedido e decidido.** Pedidos de férias e atestados herdam de `Solicitacao`, onde ficam, uma vez só, o ciclo de status e quem decidiu e quando.
- **Passar funções em vez de criar dependências.** O banco de horas recebe uma função `dispensado(dia)` e não sabe se a dispensa é férias ou afastamento. Os períodos de férias recebem uma função que conta as faltas. Quando os afastamentos surgiram, o banco de horas não mudou.
- **Calcular em vez de guardar.** Os dias usados e os dias de direito de um período são calculados na hora, a partir dos pedidos e das faltas. Assim, cancelar um pedido ou justificar uma falta devolve os dias sem nenhuma conta manual.
- **Rotinas sem uma pessoa por trás.** O agendador roda a cada entrada no sistema e gera os avisos. Num servidor, um agendador de tarefas faria o mesmo uma vez por dia.
- **Fotografia em vez de referência.** O holerite copia o nome, o cargo, o setor e os valores do mês. Se a pessoa mudar de cargo depois, o holerite antigo continua dizendo o que era verdade naquele mês.
- **Mudança de salário com duas pessoas.** O analista pede e a gerente decide, como na folha: quem gera não aprova. O pedido guarda a matrícula, e não o objeto, porque o objeto da pessoa é trocado quando ela é promovida.
- **Relatórios guardam valores, não textos.** Cada coluna sabe o seu tipo (dinheiro, data, percentual...). A tela formata como `R$ 1.234,50`, e o CSV grava `1234,50`, que a planilha consegue somar. Um relatório novo não precisa de código de tela nem de exportação.
- **Regras repetidas num mixin.** Gestor e GerenteRH avaliam e definem metas do mesmo jeito; só muda quem cada um lidera. As regras ficam na classe `Lider`, que os dois herdam junto com a classe principal (herança múltipla), e cada um implementa `liderados()`.
- **Avisar sem proibir.** A gerente de RH herda tudo da analista, inclusive gerar a folha. Proibir isso na classe quebraria o Princípio da Substituição de Liskov: onde o sistema espera uma `AnalistaRH`, uma `GerenteRH` precisa funcionar igual. A regra que de fato importa (quem gera não aprova) fica em `aprovar_folha`, e a interface avisa a gerente antes de ela gerar.
- **Uma lista para o que é da pessoa.** Na promoção, o objeto muda de classe, mas senha, histórico, férias, ponto, benefícios e desempenho são da pessoa. Eles ficam listados uma vez só em `ESTADO_DA_PESSOA`, e `Funcionario.a_partir_de` copia todos com `getattr` e `setattr`. Um teste confere que nenhum atributo novo ficou de fora da lista.
- **Novidade não é pendência.** Pendências (férias vencidas, atestados, vagas a abrir) vão para quem precisa resolver. Novidades (meta nova, avaliação recebida, etapa de uma candidatura) só a própria pessoa vê, durante uma semana.
- **O que a lei dá a cada vínculo fica no vínculo.** FGTS, férias com terço, 13º e hora extra são atributos de classe de `VinculoCLT`, `VinculoEstagio` e `VinculoPJ`. A calculadora só pergunta (`vinculo.PAGA_DECIMO_TERCEIRO`), sem um `if` para cada tipo de contrato.
- **Encargo não é desconto.** O FGTS entra no holerite com um tipo próprio (`TipoItem.ENCARGO`): aparece para a pessoa, soma no custo da empresa e fica fora do líquido.
- **Uma folha por mês e por tipo.** Novembro pode ter a folha mensal e a 1ª parcela do 13º. A `Empresa` guarda as folhas num dicionário cuja chave é a tupla (competência, tipo).
- **O visual num lugar só.** As telas não escrevem cores nem molduras: elas chamam `tela.secao`, `tela.tabela`, `tela.sucesso` e as outras funções de `interface/tela.py`. Mudar o visual do programa inteiro é mudar um arquivo. As cores só ligam num terminal de verdade, então os testes e os arquivos de saída saem limpos.
- **Senha só como hash.** A senha é guardada como hash PBKDF2 com sal aleatório e 600 mil iterações, e conferida com comparação em tempo constante. No primeiro acesso, a pessoa cria a própria senha, e o RH pode apagar a senha de quem esqueceu.
- **Prévia antes de agir.** A rescisão é calculada por `CalculadoraRescisao` sem mudar nada; só depois da confirmação o `AnalistaRH.rescindir()` desliga a pessoa e guarda a `Rescisao`, imutável como um holerite. O saldo do mês sai da mesma conta da folha (`CalculadoraFolha.itens_do_mes()`), e a folha do mês deixa a pessoa de fora.
- **A importação em três passos.** Ler a planilha, conferir cada linha (juntando todos os erros dela) e só então admitir. Cada admissão passa pelas mesmas regras de uma admissão pela tela.
- **Bibliotecas de fora só onde são usadas.** O `reportlab` (PDF) e o `openpyxl` (Excel) são importados dentro das funções que geram arquivos. Sem eles, o sistema abre normalmente, e só essas opções avisam o que instalar.
- **Restaurar sem perder nada.** Antes de restaurar um backup, o sistema confere se ele abre e guarda o estado de agora como mais um backup. Depois, o programa recarrega a empresa do arquivo, para nenhum menu salvar por cima os dados antigos que estavam na memória.
