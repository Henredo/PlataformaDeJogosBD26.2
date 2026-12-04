# Plataforma de Jogos

Catálogo digital construído sobre o esquema relacional original do projeto. O banco e a aplicação usam PostgreSQL; a interface web conversa com uma API HTTP em Python e `pyodbc`.

## Modelo

O esquema mantém as entidades `jogo`, `publicadora`, `franquia`, `desenvolvedora`, `categoria` e `preco_regional`, além das associações N:M `jogo_categoria` e `jogo_desenvolvedora`. Foram acrescentadas apenas a tabela de auditoria e objetos SQL derivados (índices, funções, gatilhos, visões e visões materializadas).

O documento inicial e o diagrama divergem quanto à franquia: o diagrama marca `id_franquia` como obrigatório, enquanto o texto permite jogos sem franquia e o exemplo do próprio projeto prevê esse caso. A implementação deixa a FK opcional (`NULL`) para aceitar jogos independentes sem perder a relação quando houver franquia.

## Requisitos

- PostgreSQL 12 ou superior.
- Python 3.10 ou superior.
- Driver ODBC PostgreSQL Unicode instalado e disponível ao sistema.

## Instalação do banco

Crie o banco uma vez:

```sql
CREATE DATABASE plataforma_jogos;
```

Na pasta `PlataformaDeJogos`, force UTF-8 no cliente e execute os scripts na ordem indicada a partir da raiz do projeto:

```powershell
$env:PGCLIENTENCODING = 'UTF8'
psql -U postgres -d plataforma_jogos -f database\01_schema.sql
psql -U postgres -d plataforma_jogos -f database\02_seed.sql
psql -U postgres -d plataforma_jogos -f database\03_routines.sql
psql -U postgres -d plataforma_jogos -f database\04_views.sql
psql -U postgres -d plataforma_jogos -f database\07_corrigir_codificacao.sql
psql -U postgres -d plataforma_jogos -f database\08_jogos_populares_24.sql
```

O script `07_corrigir_codificacao.sql` repara texto já salvo com a codificação incorreta; ele pode ser executado novamente sem alterar texto já corrigido. O script `08_jogos_populares_24.sql` insere 24 jogos de exemplo e pode ser reexecutado sem duplicar jogos. `database\05_consultas.sql` contém consultas demonstrativas. `database\06_acessos.sql` é opcional e deve ser executado por um usuário com permissão para criar roles. Para atualizar as visões materializadas depois de alterações, execute:

```sql
CALL pr_atualizar_relatorios();
```

### Instalação automática (alternativa aos comandos `psql`)

Com o `.env` configurado e as dependências instaladas, um único comando cria o banco (se necessário) e aplica os scripts 01, 02, 03, 04 e 07, mostrando uma verificação das views ao final:

```powershell
python database/aplicar_scripts.py --criar-banco
```

Opções: `--com-populares` inclui o script 08 e `--com-acessos` inclui o 06 (exige permissão para criar roles). Os scripts são idempotentes.

## API e interface web

Instale dependências e crie `.env` com base em `.env.example`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edite `DB_DRIVER`, `DB_SERVER`, `DB_PORT`, `DB_DATABASE`, `DB_USER` e `DB_PASSWORD` no `.env`, depois inicie:

```powershell
python app.py
```

Acesse `http://127.0.0.1:8000`. Uma porta alternativa pode ser definida com `python app.py --port 8080`.

### Rotas

- `GET /api/status`, `GET /api/metrics`
- `GET /api/games?busca=...&categoria=...&ordem=...`, `GET /api/games/{id}`
- `POST /api/games`, `PUT /api/games/{id}`, `DELETE /api/games/{id}`
- `GET /api/categories`, `/api/publishers`, `/api/developers`, `/api/franchises`
- `POST /api/categories`, `/api/publishers`, `/api/developers`, `/api/franchises` para incluir novas referências no catálogo
- `PUT /api/{categories|publishers|developers|franchises}/{id}` e `DELETE` na mesma rota para editar e excluir referências. Publicadoras com jogos vinculados não podem ser excluídas (HTTP 409); ao excluir franquia, os jogos ficam independentes; ao excluir categoria ou desenvolvedora, apenas a associação é removida
- `GET /api/advanced/query?tipo=...&valor=...` para executar consultas predefinidas com filtros, joins, conjuntos, subconsultas, agregações `ROLLUP`/`CUBE`, `CASE`, CTEs, funções de janela, views, auditoria, metadados e funções armazenadas
- `GET /api/advanced/query?tipo=custom-relations&relacao_a=jogo&relacao_b=publicadora&juncao=inner` para montar uma junção selecionando duas relações e seu tipo
- `POST /api/advanced/refresh` e `POST /api/advanced/regional-price` para as procedures do catálogo
- `GET /api/games/{id}/regional-prices` lista os preços regionais de um jogo e `DELETE /api/games/{id}/regional-prices/{pais}` exclui um deles; criar ou atualizar continua em `POST /api/advanced/regional-price` (UPSERT)

Os endpoints de escrita usam parâmetros preparados e validam os dados antes de persistir. O cadastro/edição do jogo e suas associações são confirmados em uma única transação. Não exponha o servidor diretamente à internet: esta versão acadêmica não implementa autenticação ou autorização.

Em cada cartão de jogo, o botão **Preços** abre a janela de preços regionais, onde é possível ver, adicionar, editar e excluir o valor por país.

Na interface, o botão **Gerenciar cadastros** abre uma janela para listar, cadastrar, editar e excluir publicadoras, franquias, desenvolvedoras e categorias.

Na interface, o painel **Laboratório SQL** fica recolhido até ser aberto. Ele usa uma lista permitida de consultas parametrizadas em vez de executar texto SQL digitado livremente. Além dos exemplos existentes, é possível selecionar duas relações ligadas e um tipo de junção; `CROSS JOIN` permite combinar tabelas sem uma chave. O visual usa uma paleta inspirada em Catppuccin Mocha e uma organização de loja/biblioteca de jogos.

## Console (terminal)

Além da interface web, o catálogo pode ser operado pelo terminal, com as mesmas validações e consultas da API:

```powershell
python console.py
```

O menu permite listar, buscar, detalhar, cadastrar, editar e excluir jogos, executar as consultas do Laboratório SQL (inclusive junções entre duas relações à escolha), atualizar preços regionais e as views materializadas pelas procedures, ver métricas do catálogo e gerenciar (listar, cadastrar, editar e excluir) publicadoras, franquias, desenvolvedoras e categorias.

## Docker

Para subir PostgreSQL e aplicação juntos, sem instalar driver ODBC nem executar scripts manualmente:

```powershell
docker compose up --build
```

Acesse `http://127.0.0.1:8000`. Os scripts 01, 02, 03, 04 e 07 são aplicados automaticamente na primeira criação do volume; `docker compose down -v` remove containers e dados. A senha do banco pode ser definida com a variável `DB_PASSWORD` (padrão local: `postgres_local`). No Docker o servidor escuta em `0.0.0.0` (variável `APP_HOST`); fora dele, o padrão continua `127.0.0.1`.

## Segurança do repositório

O arquivo `.env` contém credenciais e não deve ser versionado (ele está no `.gitignore`). Use apenas o `.env.example` como modelo.
