# Mapa de comandos SQL

Este mapa indica onde os comandos estão escritos e como se aplicam ao catálogo. As referências apontam para as linhas atuais dos arquivos; números de linha do código podem mudar conforme novas alterações. Os exemplos do Laboratório SQL também aparecem como opções no `Interface/index.html`.

## Comandos pedidos

| Comando | Arquivo e linha(s) | Para que serve em SQL | Uso neste projeto |
|---|---|---|---|
| `INSERT` | `app.py:148,154,162,169` (cadastro de referências); `app.py:725,746,751` (jogo e associações); `database/02_seed.sql:5,35,49,61,74`; `database/08_jogos_populares_24.sql:7,77,111,141,162` | Insere linhas em tabelas. | Cadastra entidades, jogos, associações N:M e preços. O lote de exemplo pode ser repetido sem duplicar os títulos; veja `ON CONFLICT`/`NOT EXISTS` no seed. |
| `SELECT` | `app.py:179` e `app.py:185` em diante; `database/05_consultas.sql:6` em diante | Lê colunas e linhas, opcionalmente filtrando, juntando e ordenando. | É a base da API de catálogo, métricas, resultados avançados e relatórios. |
| `VIEW` | `database/04_views.sql:4,33,42,47,52` | Cria uma consulta nomeada, reutilizável como uma relação. | As views consolidam o catálogo (`vw_catalogo_jogos`), preços, resumos e jogos sem categoria; são consultadas em `app.py:342-344`. |
| `UNION` | `app.py:243`; `database/05_consultas.sql:35` | Combina resultados compatíveis e elimina duplicatas. | Compara os nomes de publicadoras e desenvolvedoras no exemplo `set-union`. |
| `INTERSECT` | `app.py:249`; `database/05_consultas.sql:39` | Retorna apenas valores presentes nos dois resultados. | Mostra nomes que existem tanto entre publicadoras quanto entre desenvolvedoras (`set-intersect`). |
| Junção externa (`LEFT JOIN` / `OUTER JOIN`) | `app.py:209,216,223`; `database/05_consultas.sql:14,49-50`; `database/04_views.sql:31,38-39` | Mantém linhas sem correspondência de um lado (`LEFT`), de ambos (`FULL OUTER`) ou do lado direito (`RIGHT OUTER`). | Mostra jogos sem franquia, publicadoras sem jogos e relações ainda sem associação. |
| `USING` | `app.py:202,209,216,223,231,314,323`; `database/05_consultas.sql:13-14` | Forma uma junção usando a mesma coluna-chave presente nas duas relações. | Relaciona jogos a publicadoras/franquias e tabelas de associação por IDs correspondentes. |
| `GROUP BY` | `app.py:268,279,289,310,338`; `database/04_views.sql:40,59,76` | Agrupa linhas para aplicar agregações como `COUNT`, `AVG` ou `SUM`. | Resume ofertas por moeda, jogos por publicadora/categoria e lançamentos por ano. |
| `BETWEEN` | `app.py:383`; opção da interface `Interface/index.html:84` | Testa se um valor está dentro de um intervalo inclusivo. | `price-range` recebe dois preços validados e filtra `jogo.preco` por ambos os limites. |
| `LIKE` / `ILIKE` | `app.py:365-372,570`; `database/03_routines.sql:30`; `database/05_consultas.sql:7`; opções da interface `Interface/index.html:83-84` | Compara texto com curingas (`%` e `_`); `LIKE` diferencia maiúsculas no PostgreSQL, enquanto `ILIKE` não. | O Laboratório SQL oferece ambas as formas com parâmetros preparados: `search-like` testa `LIKE` e `search` mantém a busca insensível a maiúsculas com `ILIKE`. |
| `DISTINCT` | `app.py:179,617` | Elimina linhas duplicadas, ou conta valores únicos com `COUNT(DISTINCT ...)`. | Lista moedas distintas e conta publicadoras diferentes nas métricas. |
| `EXISTS` | `app.py:395,571`; `database/03_routines.sql:31`; `database/05_consultas.sql:28` | É verdadeiro quando a subconsulta encontra pelo menos uma linha correlacionada. | Filtra jogos com preço regional ou categoria sem multiplicar linhas do jogo pela quantidade de relações. |
| `NOT EXISTS` | `app.py:185`; `database/04_views.sql:50`; `database/02_seed.sql:47`; opção da interface `Interface/index.html:87` | É verdadeiro quando a subconsulta não encontra linhas. | Lista jogos sem categoria e impede duplicar jogos ao carregar os dados de exemplo. A grafia SQL correta é `NOT EXISTS` (não `NOT EXIST`). |

**Conclusão da verificação:** todos os conceitos da lista estão implementados. O `LIKE` literal foi acrescentado ao Laboratório SQL como busca sensível a maiúsculas; a busca original `ILIKE` continua disponível. Os demais aparecem em consultas SQL da API, views, seeds ou exemplos manuais. A API também oferece `UNION ALL`, `EXCEPT`, `INNER/NATURAL/CROSS JOIN`, `HAVING`, `ROLLUP` e `CUBE`.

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
