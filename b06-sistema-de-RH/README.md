# B06 · Sistema de RH com POO

Sistema de recursos humanos que roda no terminal, feito para praticar **orientação a objetos em Python** aos poucos, um conceito de cada vez. Cada pessoa entra com matrícula e senha e vê um menu diferente, conforme o papel dela na empresa. Os dados são salvos em JSON, e cada mudança fica registrada com o momento exato e o autor.

**Situação:** fase 1 de 4 concluída (pessoas, organização, armazenamento e auditoria), com 272 testes automatizados.

## O que o sistema faz

| Quem | O que pode fazer |
|---|---|
| Qualquer funcionário | Ver os próprios dados e o histórico, atualizar e-mail e telefone, trocar a senha. |
| Gestor | Tudo o que o funcionário faz, e ver a equipe do setor que gerencia. |
| Analista de RH | Admitir, desligar, reajustar salário, alterar cargo, transferir de setor, redefinir senha, cadastrar setores e cargos e consultar o registro de mudanças. |
| Gerente de RH | Tudo o que o analista faz, e promover a gestor, definir o gestor de um setor e mudar faixas salariais. |

Algumas regras que o sistema garante:

- CPF, e-mail e telefone são validados antes de serem guardados. O CPF é conferido pelos dígitos verificadores.
- O salário precisa estar dentro da faixa do cargo, e uma faixa nova só é aceita se o salário de todos os funcionários ativos daquele cargo couber nela.
- Desligar não apaga ninguém: o funcionário fica inativo, e os dados e o histórico continuam guardados.
- Toda mudança fica registrada com a data do fato, o momento do registro e a matrícula de quem fez. A senha nunca aparece no registro, e na troca de contato só entra o nome do campo que mudou.
- As senhas são guardadas só como hash PBKDF2 com sal, nunca em texto.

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
| 4 | Ana Souza, gestora do setor de TI |
| 3, 5, 6, 8 | Funcionários comuns |
| 7 | Gustavo Prado, desligado (não consegue entrar) |

O menu principal da gerente de RH:

```
============================================================
                 Carla Lima · Gerente de RH
============================================================
  1. Funcionários
  2. Setores e cargos
  3. Gerência
  4. Meus dados
  0. Sair
```

Os dados ficam em `dados/empresa.json`, que não vai para o repositório. Para começar do zero, basta apagar esse arquivo. O arquivo [`dados/exemplo/empresa.json`](dados/exemplo/empresa.json) mostra o formato salvo.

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

## Estrutura

```
b06-sistema-de-RH/
├── rh/                 regras do sistema (não sabem nada de terminal nem de JSON)
│   ├── pessoas/        Pessoa, Funcionario, Gestor, AnalistaRH, GerenteRH, histórico
│   ├── organizacao/    Empresa, Setor, Cargo
│   ├── armazenamento/  salvar e carregar em JSON
│   ├── excecoes.py
│   ├── validacao.py
│   ├── formatacao.py
│   └── senha.py
├── interface/          menus do terminal
├── testes/             um arquivo de teste para cada módulo
├── dados/              dados salvos (só o exemplo vai para o repositório)
└── docs/               diagramas UML
```

## Diagramas

A documentação completa, com a notação usada e as decisões de projeto, está em [`docs/`](docs/README.md).

Classes da fase 1, já implementadas:

![Classes de pessoas e organização](docs/classes/classes_pessoas.svg)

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
| 2 | Férias, ponto e afastamentos | 🔲 A fazer |
| 3 | Folha de pagamento, benefícios e reajustes | 🔲 A fazer |
| 4 | Avaliação de desempenho e recrutamento | 🔲 A fazer |