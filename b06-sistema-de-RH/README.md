# B06 · Sistema de RH com POO

Sistema de recursos humanos que roda no terminal, feito para praticar **orientação a objetos em Python** aos poucos, um conceito de cada vez. Cada pessoa entra com matrícula e senha e vê um menu diferente, conforme o papel dela na empresa. Os dados são salvos em JSON, e cada mudança fica registrada com o momento exato e o autor.

**Situação:** fases 1, 2 e 3 de 4 concluídas (pessoas, organização, armazenamento, auditoria, férias, ponto, afastamentos, folha de pagamento, benefícios, reajustes e relatórios). Na fase 4, o desempenho (avaliações, metas e treinamentos) e o recrutamento (vagas, candidatos e processo seletivo) estão prontos; falta a revisão final. São 856 testes automatizados.

## O que o sistema faz

| Quem | O que pode fazer |
|---|---|
| Qualquer funcionário | Bater ponto, ver o banco de horas, pedir e cancelar férias, enviar atestado, ver os avisos do dia, ver os próprios holerites, benefícios, avaliações, metas e treinamentos, ver as vagas abertas, candidatar-se e acompanhar as candidaturas, estimar o salário líquido, ver os próprios dados e o histórico, atualizar e-mail e telefone, trocar a senha. |
| Gestor | Tudo o que o funcionário faz, e, no menu "Minha equipe", ver a equipe do setor que gerencia, aprovar ou recusar as férias dela, justificar faltas, avaliar o desempenho, definir e concluir metas e pedir vagas para o setor. |
| Analista de RH | Admitir, desligar, transferir de setor, pedir reajuste ou mudança de cargo, alterar o vínculo (CLT, estágio ou PJ), informar dependentes, conceder e retirar benefícios, gerar a folha do mês e marcar como paga, validar atestados, registrar afastamentos, lançar batidas esquecidas, redefinir senha, cadastrar setores e cargos, consultar o registro de mudanças, registrar treinamentos, ver o desempenho de qualquer pessoa, conduzir o recrutamento (abrir vagas, cadastrar candidatos, mover as etapas e contratar) e tirar relatórios em CSV. |
| Gerente de RH | Tudo o que o analista faz, e promover a gestor, definir o gestor de um setor, mudar faixas salariais, decidir as férias de quem não tem gestor, aprovar a folha, decidir os pedidos de reajuste, aplicar o reajuste coletivo e avaliar e definir metas para os gestores e para quem está num setor sem gestor. |

Algumas regras que o sistema garante:

- CPF, e-mail e telefone são validados antes de serem guardados. O CPF é conferido pelos dígitos verificadores.
- O salário precisa estar dentro da faixa do cargo, e uma faixa nova só é aceita se o salário de todos os funcionários ativos daquele cargo couber nela.
- Desligar não apaga ninguém: o funcionário fica inativo, e os dados e o histórico continuam guardados.
- Toda mudança fica registrada com a data do fato, o momento do registro e a matrícula de quem fez. A senha nunca aparece no registro, e na troca de contato só entra o nome do campo que mudou.
- As senhas são guardadas só como hash PBKDF2 com sal, nunca em texto.
- As férias seguem a CLT: 30 dias a cada 12 meses, divididos em até 3 partes (uma com pelo menos 14 dias, as outras com pelo menos 5), sem começar na sexta nem no sábado. As faltas sem justificativa diminuem os dias, pela tabela do art. 130.
- O ponto alterna entrada e saída sozinho. Dias de férias, afastamento e falta justificada não cobram jornada nem viram falta.
- O atestado guarda só as datas e o arquivo, sem o diagnóstico, porque é um dado de saúde (dado sensível pela LGPD).
- A cada entrada no sistema, rotinas automáticas conferem tudo e geram avisos: férias vencidas ou a vencer, ponto em aberto, férias sem decisão, atestados pendentes e faltas. Cada papel vê só os avisos que lhe cabem.
- A folha calcula o INSS e o IRRF pelas tabelas de 2026 (Portaria Interministerial MPS/MF nº 13/2026 e Lei 15.270/2025), com dependentes, salário proporcional a quem entrou ou saiu no meio do mês e desconto das faltas sem justificativa. Estágio só paga IRRF, e PJ não tem desconto.
- Quem gera a folha não pode aprová-la. Depois de aprovada, ela não muda mais, e cada holerite guarda uma fotografia do mês: nome, cargo e valores daquele momento.
- O vale-transporte custa à pessoa no máximo 6% do salário, e nunca mais do que o valor do vale (Lei 7.418/1985). Os benefícios são descontados depois do INSS e do IRRF.
- Salário e cargo só mudam por pedido do analista aprovado pela gerente, e quem pediu não decide. O reajuste coletivo vale para os ativos CLT e é tudo ou nada: se alguém sair da faixa do cargo, ninguém é reajustado.
- A avaliação de desempenho vai de 1 a 5, uma vez por ano, e só depois dos 90 dias de experiência. As notas 1, 2 e 5 precisam de um comentário que as justifique. Quem avalia é o gestor do setor; os gestores e quem está num setor sem gestor são avaliados pela gerente de RH.
- Uma meta tem prazo e termina atingida ou não atingida, uma vez só. Meta com o prazo vencido e sem conclusão gera aviso.
- Durante uma semana, a pessoa vê nos avisos as novidades dela: meta nova, meta concluída, avaliação recebida e mudança de etapa numa candidatura. Essas novidades só a própria pessoa vê.
- Uma vaga é pedida pelo gestor e aberta pelo RH. A seleção segue as etapas inscrita, triagem, entrevista e aprovada, sem pular nenhuma, e reprovar exige o motivo, que é o retorno para a pessoa. Vaga interna só aceita funcionários.
- Só quem foi aprovado pode ser contratado. Quem vem de fora é admitido; um funcionário muda de setor, e o novo cargo e salário viram um pedido de reajuste para a gerente aprovar. A vaga fecha, e as outras candidaturas são encerradas.
- Os relatórios são calculados na hora e podem ser exportados para CSV, que abre direto no Excel e no LibreOffice, com acentos e números em formato brasileiro.

## Como rodar

É preciso ter o Python 3.10 ou mais novo. Da pasta deste projeto:

```
python -m interface
```

Na primeira vez, escolha **1** para usar a empresa de exemplo. No primeiro acesso de cada matrícula, a pessoa cria a própria senha.

| Matrícula | Quem é |
|---|---|
| 1 | Carla Lima, gerente de RH |
| 2 | Davi Melo, analista de RH |
| 4 | Ana Souza, gestora do setor de TI (tem um pedido de férias da equipe para decidir e ainda precisa avaliar a Helena neste ano) |
| 3, 5, 6, 8 | Funcionários comuns, com 3 semanas de ponto simuladas. O Elias (5) é PJ, a Helena (8) tem um pedido de reajuste esperando a gerente, e a Fernanda (6) concorre à vaga interna de coordenadora. |
| 7 | Gustavo Prado, desligado (não consegue entrar) |

O menu principal da gerente de RH:

```
============================================================
                 Carla Lima · Gerente de RH
============================================================
  1. Avisos (7)
  2. Funcionários
  3. Ponto e afastamentos
  4. Remuneração
  5. Folha de pagamento
  6. Desempenho
  7. Recrutamento
  8. Setores e cargos
  9. Relatórios
  10. Gerência
  11. Meus dados
  0. Sair
```

Há também três vagas: uma de desenvolvedor com três candidatos de fora (um na entrevista, uma na triagem e um reprovado), a vaga interna da Fernanda e uma que a Ana pediu e o RH ainda não abriu.

A empresa de exemplo já tem a folha do mês passado, gerada pelo Davi, aprovada pela Carla e paga. Para ver uma folha nova sendo aprovada, gere a do mês atual entrando como Davi e aprove entrando como Carla.

Os dados ficam em `dados/empresa.json`, que não vai para o repositório. Os relatórios exportados vão para `dados/relatorios/`, que também fica de fora. Para começar do zero, basta apagar esse arquivo. O arquivo [`dados/exemplo/empresa.json`](dados/exemplo/empresa.json) mostra o formato salvo.

## Testes

```
python -m pip install pytest
python -m pytest
```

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
│   ├── excecoes.py
│   ├── validacao.py
│   ├── formatacao.py
│   ├── datas.py
│   ├── dinheiro.py     arredondamento em centavos
│   ├── solicitacao.py  a base de férias, atestados e reajustes
│   └── senha.py
├── interface/          menus do terminal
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
| Revisão final | Interface do terminal, documentação e diagramas | 🔲 A fazer |
