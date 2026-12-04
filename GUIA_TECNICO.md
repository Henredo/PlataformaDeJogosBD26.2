# Guia técnico da Plataforma de Jogos

## Visão geral

O projeto é um catálogo web de jogos. A interface em HTML, CSS e JavaScript faz requisições HTTP para uma API Python; a API acessa o PostgreSQL usando `pyodbc` e o driver ODBC Unicode. O servidor escuta apenas em `127.0.0.1` por padrão.

## Estrutura

- `app.py`: servidor HTTP, rotas da API, validações, consultas SQL parametrizadas e serialização das respostas.
- `Interface/index.html`: estrutura da página, formulários de jogos e cadastros, filtros e Laboratório SQL.
- `Interface/css/styles.css`: layout responsivo e tema inspirado em Catppuccin Mocha.
- `Interface/js/app.js`: comunicação com a API e comportamento interativo da interface.
- `database/01_schema.sql`: tabelas, chaves, restrições e índices.
- `database/02_seed.sql` e `database/08_jogos_populares_24.sql`: dados iniciais e carga demonstrativa adicional.
- `database/03_routines.sql` e `database/04_views.sql`: funções, procedures, triggers, views e views materializadas.
- `database/05_consultas.sql`: exemplos SQL executáveis.
- `database/06_acessos.sql`: exemplo opcional de concessão de permissões de leitura.
- `database/07_corrigir_codificacao.sql`: correção de textos que tenham sido gravados com codificação incorreta.
- `tests/test_app.py`: testes unitários de validação e montagem de consultas.
- `requirements.txt` e `.env.example`: dependências Python e modelo de configuração da conexão.

O modelo relacional tem jogos, publicadoras, franquias, desenvolvedoras, categorias e preços regionais. `jogo_categoria` e `jogo_desenvolvedora` representam as associações muitos-para-muitos. A franquia do jogo é opcional para permitir títulos independentes.

## Inicialização

Crie o banco PostgreSQL e execute os scripts conforme a seção de instalação do [README](./README.md). Configure as variáveis `DB_DRIVER`, `DB_SERVER`, `DB_PORT`, `DB_DATABASE`, `DB_USER` e `DB_PASSWORD` em um arquivo `.env` local, usando `.env.example` como referência. Não publique esse arquivo.

Com as dependências instaladas e o banco disponível:

```powershell
python app.py
```

Abra `http://127.0.0.1:8000`. Uma porta diferente pode ser escolhida com `python app.py --port 8080`.

## Fluxo da API

A API recebe e devolve JSON em UTF-8. Os endpoints de jogos validam os dados e usam parâmetros ODBC para valores; a gravação de um jogo e de suas associações ocorre em uma transação.

| Método e rota | Uso |
| --- | --- |
| `GET /api/status`, `GET /api/metrics` | Estado da conexão e métricas do catálogo |
| `GET /api/games` | Listar, buscar, filtrar por categoria e ordenar |
| `GET /api/games/{id}` | Obter um jogo e suas associações |
| `POST /api/games`, `PUT /api/games/{id}`, `DELETE /api/games/{id}` | Criar, editar e remover jogos |
| `GET /api/categories`, `/api/publishers`, `/api/developers`, `/api/franchises` | Listar opções dos formulários |
| `POST /api/categories`, `/api/publishers`, `/api/developers`, `/api/franchises` | Cadastrar novas entidades de referência |
| `GET /api/advanced/query` | Executar consultas predefinidas ou a junção configurada |
| `POST /api/advanced/refresh` | Atualizar as views materializadas |
| `POST /api/advanced/regional-price` | Criar ou atualizar um preço regional via procedure |

Exemplo de criação de categoria:

```http
POST /api/categories
Content-Type: application/json

{"nome":"Estratégia","descricao":"Jogos centrados em planejamento."}
```

Exemplo de busca por título e ordenação:

```http
GET /api/games?busca=ring&ordem=price_asc
```

Uma junção configurada pela API pode ser solicitada assim:

```http
GET /api/advanced/query?tipo=custom-relations&relacao_a=jogo&relacao_b=publicadora&juncao=inner
```

Os parâmetros aceitos para `juncao` são `inner`, `left`, `right`, `full` e `cross`. Para os quatro primeiros, as relações precisam ter uma ligação declarada no modelo; tabelas associativas podem ser usadas como uma das duas relações.

## Laboratório SQL

O laboratório fica recolhido até ser aberto. As consultas existentes continuam disponíveis como exemplos. A opção **Montar junção** permite escolher duas relações, além de `INNER`, `LEFT`, `RIGHT`, `FULL OUTER` ou `CROSS JOIN`.

Para junções com condição, a API aceita apenas pares ligados por chaves conhecidas do modelo. Quando a ligação passa por uma tabela associativa, ela pode ser selecionada como uma das relações (por exemplo, jogo e `jogo_categoria`). `CROSS JOIN` permite combinar tabelas sem uma chave de ligação. As tabelas, colunas e operadores são definidos pelo servidor, não fornecidos como SQL pelo navegador; a resposta é somente leitura e limitada a 500 linhas.

## Verificações

Na raiz do projeto, os testes podem ser executados com:

```powershell
python -m unittest discover -s .\tests -v
node --check .\Interface\js\app.js
```

Esta versão é voltada a uso local e acadêmico: não possui autenticação ou autorização para usuários finais e não deve ser exposta diretamente à internet.
