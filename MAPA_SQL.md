# Mapa de comandos SQL

Este mapa indica onde os comandos estão escritos e como se aplicam ao catálogo. As referências apontam para as linhas atuais dos arquivos; números de linha do código podem mudar conforme novas alterações. Os exemplos do Laboratório SQL também aparecem como opções no `Interface/index.html`.

## Comandos pedidos

| Comando                                     | Arquivo e linha(s)                                                                                                                                                                         | Para que serve em SQL                                                                                              | Uso neste projeto                                                                                                                                              |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `INSERT`                                    | `app.py:148,154,162,169` (cadastro de referências); `app.py:725,746,751` (jogo e associações); `database/02_seed.sql:5,35,49,61,74`; `database/08_jogos_populares_24.sql:7,77,111,141,162` | Insere linhas em tabelas.                                                                                          | Cadastra entidades, jogos, associações N:M e preços. O lote de exemplo pode ser repetido sem duplicar os títulos; veja `ON CONFLICT`/`NOT EXISTS` no seed.     |
| `SELECT`                                    | `app.py:179` e `app.py:185` em diante; `database/05_consultas.sql:6` em diante                                                                                                             | Lê colunas e linhas, opcionalmente filtrando, juntando e ordenando.                                                | É a base da API de catálogo, métricas, resultados avançados e relatórios.                                                                                      |
| `VIEW`                                      | `database/04_views.sql:4,33,42,47,52`                                                                                                                                                      | Cria uma consulta nomeada, reutilizável como uma relação.                                                          | As views consolidam o catálogo (`vw_catalogo_jogos`), preços, resumos e jogos sem categoria; são consultadas em `app.py:342-344`.                              |
| `UNION`                                     | `app.py:243`; `database/05_consultas.sql:35`                                                                                                                                               | Combina resultados compatíveis e elimina duplicatas.                                                               | Compara os nomes de publicadoras e desenvolvedoras no exemplo `set-union`.                                                                                     |
| `INTERSECT`                                 | `app.py:249`; `database/05_consultas.sql:39`                                                                                                                                               | Retorna apenas valores presentes nos dois resultados.                                                              | Mostra nomes que existem tanto entre publicadoras quanto entre desenvolvedoras (`set-intersect`).                                                              |
| `USING`                                     | `app.py:202,209,216,223,231,314,323`; `database/05_consultas.sql:13-14`                                                                                                                    | Forma uma junção usando a mesma coluna-chave presente nas duas relações.                                           | Relaciona jogos a publicadoras/franquias e tabelas de associação por IDs correspondentes.                                                                      |
| `GROUP BY`                                  | `app.py:268,279,289,310,338`; `database/04_views.sql:40,59,76`                                                                                                                             | Agrupa linhas para aplicar agregações como `COUNT`, `AVG` ou `SUM`.                                                | Resume ofertas por moeda, jogos por publicadora/categoria e lançamentos por ano.                                                                               |
| `BETWEEN`                                   | `app.py:383`; opção da interface `Interface/index.html:84`                                                                                                                                 | Testa se um valor está dentro de um intervalo inclusivo.                                                           | `price-range` recebe dois preços validados e filtra `jogo.preco` por ambos os limites.                                                                         |
| `DISTINCT`                                  | `app.py:179,617`                                                                                                                                                                           | Elimina linhas duplicadas, ou conta valores únicos com `COUNT(DISTINCT ...)`.                                      | Lista moedas distintas e conta publicadoras diferentes nas métricas.                                                                                           |

## LIKE

**Referências:** `app.py:365-372`; opção `search-like` em `Interface/index.html:84`.

Compara texto usando curingas como `%` e `_`. No PostgreSQL, `LIKE` diferencia maiúsculas de minúsculas. No Laboratório SQL, `search-like` pesquisa títulos com esse operador e parâmetro preparado.

## ILIKE

**Referências:** `app.py:365-372,570`; `database/03_routines.sql:30`; `database/05_consultas.sql:7`; opções em `Interface/index.html:83,84`.

É a forma do PostgreSQL para comparar texto sem diferenciar maiúsculas de minúsculas. A opção `search` do Laboratório SQL usa `ILIKE`; a busca geral do catálogo também o utiliza.

## INNER JOIN

**Referências:** `app.py:202`; `database/02_seed.sql:43,58,72`; `database/05_consultas.sql:13`.

Retorna apenas linhas que têm correspondência nas duas relações. No projeto, relaciona cada jogo à sua publicadora e conecta jogos às tabelas de associação.

## LEFT JOIN

**Referências:** `app.py:209,314,337`; `database/02_seed.sql:44`; `database/05_consultas.sql:14,76`; `database/04_views.sql:31,38`.

Mantém todas as linhas da relação à esquerda e inclui os dados correspondentes da direita, ou `NULL` quando não há correspondência. É usado para mostrar franquias opcionais e publicadoras sem jogos associados.

## RIGHT JOIN

**Referência:** `app.py:216`; opção `join-right` em `Interface/index.html:97`.

Mantém todas as linhas da relação à direita, mesmo sem correspondência à esquerda. O exemplo lista publicadoras que ainda não têm jogos.

## FULL OUTER JOIN

**Referências:** `app.py:223`; `database/05_consultas.sql:49-50`; opção `join-full` em `Interface/index.html:98`.

Mantém as linhas correspondentes e também as linhas sem correspondência de ambos os lados. O exemplo evidencia jogos e categorias sem associação.

## NATURAL JOIN

**Referência:** `app.py:230`; opção `join-natural` em `Interface/index.html:99`.

Une relações automaticamente pelas colunas que têm o mesmo nome. O exemplo usa a chave comum entre `jogo` e `jogo_categoria`, depois relaciona a categoria.

## CROSS JOIN

**Referências:** `app.py:238`; opção `join-cross` em `Interface/index.html:100`.

Combina cada linha de uma relação com cada linha da outra, sem condição de junção. O exemplo demonstra o produto cartesiano entre publicadoras e categorias.

## ALL

**Referências:** `app.py:387-403`; `database/05_consultas.sql:59`; opção `all-regional` em `Interface/index.html:91`.

Compara um valor com todos os valores retornados por uma subconsulta. O Laboratório SQL usa `>= ALL` para encontrar jogos cujo preço é maior ou igual a todos os preços regionais da moeda selecionada.

## Subquery

Uma subconsulta é uma consulta SQL aninhada dentro de outra. No projeto, ela aparece em filtros de existência, comparações quantificadas e cálculos.

### EXISTS e NOT EXISTS

**Referências:** `app.py:185,395,571`; `database/03_routines.sql:31`; `database/04_views.sql:50`; `database/05_consultas.sql:28`; opções em `Interface/index.html:87-88`.

`EXISTS` é verdadeiro quando a subconsulta retorna pelo menos uma linha; `NOT EXISTS`, quando não retorna nenhuma. São usados para localizar jogos com preço regional, listar jogos sem categoria e evitar duplicatas nas cargas de dados.

### Subconsulta escalar

**Referência:** `app.py:191`; opção `above-average` em `Interface/index.html:89`.

A subconsulta calcula um único valor, a média dos preços, que a consulta externa compara com o preço de cada jogo.

### ANY e SOME

**Referências:** `app.py:403`; `database/05_consultas.sql:55`; opção `some-regional` em `Interface/index.html:90`.

`ANY` e `SOME` são sinônimos: a comparação é verdadeira quando corresponde a pelo menos um valor produzido pela subconsulta. O exemplo compara jogos com preços regionais em uma moeda.

## Outros comandos e construções relevantes

| Comando/construção | Arquivo e linha(s) | Finalidade geral e no projeto |
|---|---|---|
| `CREATE TABLE`, chaves e restrições | `database/01_schema.sql:5-83` | Define entidades, tipos, chaves primárias/estrangeiras, validações e auditoria. |
| `CREATE INDEX` | `database/01_schema.sql:85-91`; `database/04_views.sql:78` | Acelera pesquisas/junções usadas pelo catálogo e garante índice único da materialized view. |
| `UPDATE` | `app.py:732`; `database/03_routines.sql:50`; `database/07_corrigir_codificacao.sql:6-75` | Altera jogo e associações, atualiza preço regional por UPSERT e repara texto legado. |
| `DELETE` | `app.py:705,742-743`; gatilho em `database/03_routines.sql:70-86` | Remove jogo ou suas relações; a exclusão de jogo é registrada na auditoria pelo trigger. |
| `ON CONFLICT` | `database/02_seed.sql:10,16,24,33,85`; `database/03_routines.sql:49`; `database/08_jogos_populares_24.sql:27,35,57,75,139,160,177` | Trata colisões em cargas repetíveis e atualiza preço regional sem violar a chave. |
| `ORDER BY`, `LIMIT` | `app.py:370,383`; limite da API em `app.py:632`; ordenações no `database/05_consultas.sql` | Ordena resultados e limita consultas do Laboratório SQL a 500 linhas. |
| Agregações e `HAVING` | `app.py:264-269`; `database/05_consultas.sql:18-22` | Calcula estatísticas e filtra grupos agregados. |
| `WITH` / CTE recursiva | `app.py:304-338`; `database/05_consultas.sql:64-79` | Organiza consultas em etapas; a forma recursiva preenche anos entre lançamentos mínimo e máximo. |
| Funções de janela | `app.py:319-326`; `database/05_consultas.sql:55-60` | Calcula média e ranking por moeda sem colapsar cada linha regional. |
| Funções e procedures | `database/03_routines.sql:4-51`; chamada da API em `app.py:640-660` | Encapsulam listagem/contagem e atualização de preço; a procedure de relatórios está em `database/04_views.sql:81-90`. |
| Trigger | `database/03_routines.sql:54-86` | Normaliza o título antes de gravar e registra exclusões na tabela de auditoria. |
| `GRANT` / roles | `database/06_acessos.sql:5-20` | Demonstra permissões de leitura; é opcional e exige privilégio para criar a role. |

> Nas referências acima, `database/08_jogos_populares_24.sql` contém os `INSERT`s a partir das linhas 7, 29, 37, 59, 77, 111, 141 e 162. O seed executa `ON CONFLICT DO NOTHING` nos cadastros e associações; o bloco de jogos usa `NOT EXISTS` (linha 109).

## Acessar os exemplos pelo aplicativo

Abra **Laboratório SQL** na página principal, escolha o tipo de consulta e execute. As opções e os identificadores ficam em `Interface/index.html:83-118`; o mapa `tipo` → SQL está em `consulta_avancada` dentro de `app.py:176-425`. A montagem de relações selecionáveis e os tipos de junção fica em `app.py:430-490`. A API aceita apenas tipos predefinidos, valida tabelas/junções selecionadas e limita cada resposta; não executa texto SQL arbitrário enviado pelo usuário.
