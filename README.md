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

Na pasta `PlataformaDeJogos`, execute os scripts na ordem indicada a partir da raiz do projeto:

```powershell
psql -U postgres -d plataforma_jogos -f database\01_schema.sql
psql -U postgres -d plataforma_jogos -f database\02_seed.sql
psql -U postgres -d plataforma_jogos -f database\03_routines.sql
psql -U postgres -d plataforma_jogos -f database\04_views.sql
```

`database\05_consultas.sql` contém consultas demonstrativas. `database\06_acessos.sql` é opcional e deve ser executado por um usuário com permissão para criar roles. Para atualizar as visões materializadas depois de alterações, execute:

```sql
CALL pr_atualizar_relatorios();
```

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
- `GET /api/games?busca=...&categoria=...`, `GET /api/games/{id}`
- `POST /api/games`, `PUT /api/games/{id}`, `DELETE /api/games/{id}`
- `GET /api/categories`, `/api/publishers`, `/api/developers`, `/api/franchises`

Os endpoints de escrita usam parâmetros preparados e validam os dados antes de persistir. O cadastro/edição do jogo e suas associações são confirmados em uma única transação. Não exponha o servidor diretamente à internet: esta versão acadêmica não implementa autenticação ou autorização.

