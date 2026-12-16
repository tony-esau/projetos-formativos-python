# Documentação do sistema de RH

Diagramas UML do sistema: primeiro **o que** o sistema faz (casos de uso), depois **como** o código é organizado (classes).

## Casos de uso

| Diagrama | O que mostra |
|---|---|
| [Atores](casos-de-uso/atores.svg) | Quem usa o sistema e a hierarquia entre os atores. |
| [Funcionário e gestor](casos-de-uso/casos_funcionario_gestor.svg) | Autoatendimento do funcionário e gestão da equipe. |
| [Administração e folha](casos-de-uso/casos_administracao.svg) | Administração de pessoal, folha, aprovações da gerência e rotinas automáticas. |
| [Recrutamento](casos-de-uso/casos_recrutamento.svg) | O processo seletivo, de fora e interno. |

![Atores](casos-de-uso/atores.svg)

## Classes

Comece pela visão geral: ela mostra os pacotes do código e como eles dependem uns dos outros. Os outros diagramas detalham cada parte.

| Diagrama | Pacotes |
|---|---|
| [Visão geral](classes/classes_visao_geral.svg) | Todos, só com o nome das classes |
| [Pessoas e organização](classes/classes_pessoas.svg) | `rh.pessoas`, `rh.organizacao`, `rh.excecoes` |
| [Férias, ponto e afastamentos](classes/classes_ferias_ponto.svg) | `rh.ferias`, `rh.ponto`, `rh.rotinas` |
| [Folha, benefícios e reajustes](classes/classes_folha.svg) | `rh.folha`, `rh.beneficios`, `rh.relatorios` |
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
| método sublinhado | método da classe | `@classmethod` |
| `«enumeration»` | lista fechada de valores | `Enum` |
| caixa tracejada | classe detalhada em outro diagrama | — |
| △ | herança | `class Gestor(Funcionario):` |
| ◆ | composição: a parte não existe sem o todo | o objeto é criado e guardado pelo dono |
| → | associação: um objeto conhece o outro | um atributo aponta para o outro objeto |
| ⇢ `«use»` | dependência: usa o outro só dentro de um método | recebe como parâmetro ou chama |

## Decisões de projeto

- **Papéis por herança.** Gestor, Analista de RH e Gerente de RH herdam de `Funcionario`. Como um objeto não muda de classe, a promoção cria um objeto novo com `Gestor.a_partir_de(funcionario)` e substitui o antigo na `Empresa`. Em sistemas maiores, papéis que mudam com o tempo costumam ser modelados por composição.
- **Vínculos por composição (padrão Strategy).** O funcionário **tem** um vínculo (CLT, estágio ou PJ), em vez de **ser** um. Assim, um gestor pode ser CLT ou PJ sem criar uma classe para cada combinação, e a folha calcula qualquer vínculo do mesmo jeito.
- **Status com regras de transição.** Solicitações de férias, atestados e reajustes só mudam de status pelos caminhos permitidos, por exemplo, uma solicitação recusada não pode ser aprovada depois.
- **Desligar não apaga.** O funcionário desligado fica com `ativo = False` e a data do desligamento, para o histórico continuar existindo.
- **Regras separadas do armazenamento.** Nenhuma classe de regra sabe que os dados vão para JSON. Isso fica em `rh.armazenamento`.