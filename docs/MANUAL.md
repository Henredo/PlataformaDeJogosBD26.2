# Manual de funcionamento

## Visão geral

O projeto é um catálogo web de jogos. O navegador carrega a interface estática e envia requisições HTTP para uma API em Python; a API consulta e altera dados em PostgreSQL por meio de `pyodbc`. O esquema relacional, dados iniciais e objetos SQL ficam em `database/`.

```text
Navegador
  └─ Interface/index.html + Interface/js/app.js + Interface/css/styles.css
       └─ API HTTP (app.py)
            └─ pyodbc + driver ODBC PostgreSQL
                 └─ PostgreSQL
```

## Estrutura de pastas e arquivos

- `app.py`: servidor HTTP, validação de dados, conexão com o banco, rotas REST e consultas predefinidas.
- `Interface/`: cliente web estático. `index.html` contém as telas, `js/app.js` trata eventos e chama a API, e `css/styles.css` define a apresentação.
- `database/01_schema.sql`: tabelas, chaves, restrições e índices.
- `database/02_seed.sql`: conjunto inicial pequeno para validar o catálogo.
- `database/03_routines.sql`: funções, procedures e triggers.
- `database/04_views.sql`: views e materialized views.
- `database/05_consultas.sql`: exemplos SQL que podem ser executados manualmente.
- `database/06_acessos.sql`: exemplo opcional de role e permissões.
- `database/07_corrigir_codificacao.sql`: reparo de dados antigos com texto corrompido; não é necessário para um banco novo.
- `database/08_jogos_populares_24.sql`: lote adicional de jogos e relações de exemplo.
- `tests/test_app.py`: testes unitários de validação, construção de consultas e junções.
- `requirements.txt`: dependências Python da API (`pyodbc` e `python-dotenv`).
- `Dockerfile` e `compose.yaml`: imagem da aplicação e orquestração do app com PostgreSQL.

## Inicialização com Docker Compose

Pré-requisitos: Docker Desktop (Windows/macOS) ou Docker Engine com Compose v2. Na raiz do projeto:

```powershell
docker compose up --build
```

O serviço `db` usa PostgreSQL 16, persiste os dados no volume `postgres_data` e executa scripts SQL somente quando cria um diretório de dados vazio. O fluxo é esquema → seed pequeno → rotinas → seed adicional → views. A API espera o healthcheck do PostgreSQL antes de iniciar. Ela usa o driver ODBC instalado na imagem, conecta ao host de serviço `db` e escuta em `0.0.0.0:8000`.

- Interface: `http://localhost:8000`
- API de disponibilidade: `http://localhost:8000/api/status`
- PostgreSQL no host: `localhost:5432`

Para encerrar e apagar o volume persistido:

```powershell
docker compose down -v
```

`down -v` remove permanentemente os dados do banco desse projeto. Sem `-v`, os dados continuam no volume e os scripts de inicialização não são repetidos. As credenciais padrão `postgres/postgres` são exclusivamente para desenvolvimento local; defina `DB_USER` e `DB_PASSWORD` no ambiente ou no `.env` se precisar alterá-las. `APP_PORT` e `POSTGRES_PORT` alteram as portas publicadas.

O projeto também pode rodar sem Docker: instale Python 3.10+, o driver ODBC PostgreSQL Unicode e as dependências, configure as variáveis `DB_DRIVER`, `DB_SERVER`, `DB_PORT`, `DB_DATABASE`, `DB_USER` e `DB_PASSWORD` e execute `python app.py`. O servidor local usa `127.0.0.1:8000`; `--host` e `--port` podem ajustar endereço e porta.

## Banco de dados

As entidades centrais são `jogo`, `publicadora`, `franquia`, `desenvolvedora`, `categoria` e `preco_regional`. `jogo_categoria` e `jogo_desenvolvedora` implementam relações muitos-para-muitos. `jogo.id_franquia` pode ser nulo, pois jogos sem franquia são válidos. `auditoria_jogos` registra exclusões de jogos.

Para inicialização manual, execute os scripts na ordem:

1. `01_schema.sql`
2. `02_seed.sql`
3. `03_routines.sql`
4. `08_jogos_populares_24.sql` (opcional; omita se quiser somente a amostra menor)
5. `07_corrigir_codificacao.sql` (somente se precisar corrigir dados legados)
6. `04_views.sql`

`05_consultas.sql` é uma coleção demonstrativa, não uma etapa necessária de criação. `06_acessos.sql` é opcional e exige permissão para criar roles. `07_corrigir_codificacao.sql` é apenas para reparar dados legados. A ordem do Compose coloca os seeds antes das views materializadas, para os relatórios começarem populados.

As tabelas de catálogo e suas restrições estão em `database/01_schema.sql`. A view `vw_catalogo_jogos` reúne jogo, publicadora, franquia e nomes das associações. `vw_resumo_categorias`, `vw_precos_regionais`, `vw_jogos_sem_categoria` e `vw_jogos_por_desenvolvedora` oferecem outros recortes. As materialized views guardam resumos e precisam ser atualizadas quando seus dados-base mudam; a API disponibiliza essa operação.

## API HTTP

Todas as rotas são servidas por `app.py`. Respostas são JSON; entradas dos endpoints de escrita são verificadas e enviadas ao banco com parâmetros preparados. O SQL arbitrário não é aceito pelo Laboratório SQL.

| Método e rota | Uso |
|---|---|
| `GET /api/status` | Verifica conectividade com o banco. |
| `GET /api/metrics` | Retorna total de jogos, preço médio e total de publicadoras. |
| `GET /api/games?busca=&categoria=&ordem=` | Lista jogos, com busca e categoria opcionais e ordenação permitida. |
| `GET /api/games/{id}` | Lê um jogo e IDs de categorias/desenvolvedoras associados. |
| `POST /api/games` | Cadastra jogo e associações numa transação. |
| `PUT /api/games/{id}` | Atualiza jogo e substitui suas associações numa transação. |
| `DELETE /api/games/{id}` | Remove jogo; o trigger grava a auditoria. |
| `GET /api/categories`, `/api/publishers`, `/api/developers`, `/api/franchises` | Carrega opções de referência da interface. |
| `POST /api/categories`, `/api/publishers`, `/api/developers`, `/api/franchises` | Cria uma entidade de referência. |
| `GET /api/advanced/query?tipo=...&valor=...` | Executa um exemplo da lista permitida de consultas SQL. |
| `GET /api/advanced/query?tipo=custom-relations&relacao_a=...&relacao_b=...&juncao=...` | Monta uma junção entre relações permitidas e ligadas no esquema; `cross` não requer chave. |
| `POST /api/advanced/refresh` | Atualiza as materialized views de relatórios. |
| `POST /api/advanced/regional-price` | Chama a procedure de inclusão/atualização do preço regional. |

A consulta avançada limita o resultado a 500 linhas. Valores da busca e filtros são parâmetros; nomes de tabela/tipos de junção customizados são validados contra listas explícitas. Erros de validação retornam HTTP 400, conflito de restrição retorna 409, falhas de conexão com o banco retornam 503.

## Interface

`Interface/index.html` declara catálogo, formulários e o painel recolhido “Laboratório SQL”. `Interface/js/app.js` carrega listas, métricas e jogos, envia operações CRUD e renderiza resultados. A busca principal usa debounce de 200 ms. O laboratório oferece exemplos para filtros, junções, conjuntos, agregações, views, auditoria, índices e funções armazenadas; não recebe SQL livre do navegador.

## Desenvolvimento e testes

Em ambiente com dependências instaladas, os testes podem ser executados da raiz:

```powershell
python -m unittest discover -s tests
```

Os testes exercitam validação de payloads, parâmetros preparados para busca e faixa de preço, seleção permitida de relações e rejeição de entradas inválidas. O servidor acadêmico não implementa autenticação; não o exponha diretamente à internet.
