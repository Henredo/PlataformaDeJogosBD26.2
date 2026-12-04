# Relatório de cobertura dos assuntos

Este relatório compara o conteúdo de [`assuntos.txt`](./assuntos.txt) com o esquema, os scripts SQL, a API e a interface disponíveis no projeto. A classificação indica implementação observável no código, não apenas a possibilidade teórica de realizar algo com PostgreSQL.

**Coberto** significa que há implementação ou exemplo direto; **parcial** significa que existe uma aplicação relacionada, mas não cobre o conceito por completo; **não coberto** significa que não foi encontrada implementação específica.

## 1. Processamento analítico de dados

- **Parcial — análise de dados e OLAP:** estatísticas por moeda e categoria, agregações, `ROLLUP` e `CUBE` aparecem nas consultas e no Laboratório SQL.
- **Parcial — cubo de dados e implementação OLAP:** `CUBE` demonstra agregações multidimensionais, mas não há uma camada OLAP completa, dimensões analíticas independentes ou ferramentas de exploração de cubos.
- **Não coberto — armazém de dados:** não há data warehouse separado, processo ETL nem esquema estrela/floco de neve.

Evidências: `database/04_views.sql`, `database/05_consultas.sql` e `app.py`.

## 2. Modelo Entidade-Relacionamento (MER)

- **Coberto — representação de entidades e relacionamentos:** as tabelas representam jogos, publicadoras, franquias, desenvolvedoras, categorias e preços regionais; tabelas associativas representam relações muitos-para-muitos.
- **Parcial — cardinalidades e participação total/parcial:** PKs, FKs, `NOT NULL` e nulabilidade definem parte das regras. Não há diagrama MER completo nem documentação formal de todas as cardinalidades.
- **Coberto — chaves primárias:** as entidades possuem chaves primárias; tabelas associativas e preço regional usam chaves compostas onde apropriado.
- **Parcial — atributos simples, compostos, derivados e multivalorados:** os campos armazenados são simples; alguns valores derivados são produzidos em views/agregações. Listas de categorias e desenvolvedoras são representadas em tabelas associativas, não em atributos multivalorados. Não há decomposição explícita de atributos compostos.
- **Parcial — entidades fracas, redundância e redução do esquema:** tabelas associativas resolvem relações N:M e evitam repetir listas nos jogos; não há entidades fracas formalizadas nem documento de redução de esquema.

Evidências: `database/01_schema.sql` e `database/04_views.sql`.

## 3. Modelo Entidade-Relacionamento Estendido

- **Não coberto — especialização, generalização e restrições de completude:** o esquema não define hierarquias de subtipos.
- **Não coberto — agregação do MER, UML e notação estendida:** não há modelos ou diagramas dessas técnicas.
- **Parcial — padrões de projeto:** há decisões de modelagem relacionais usuais, como tabelas associativas e separação de entidades, mas elas não são apresentadas como padrões formais do MER estendido.

## 4. Normalização e dependências

- **Parcial — normalização e características de bom projeto relacional:** entidades de referência e associações N:M reduzem repetição; não existe análise documentada das formas normais.
- **Parcial — dependências funcionais e decomposição:** chaves e restrições refletem dependências básicas, mas não há demonstração de coberturas, decomposições ou preservação de dependências.
- **Parcial — dependências multivaloradas:** as associações N:M são modeladas separadamente, mas não há estudo formal de dependências multivaloradas ou decomposição correspondente.

Evidências: `database/01_schema.sql`.

## 5. Bancos de dados temporais

- **Parcial — modelagem temporal:** jogos guardam data de lançamento e data de cadastro; exclusões são registradas com horário na auditoria.
- **Não coberto — histórico temporal completo:** não há versões de alterações de jogos, intervalos de validade, consultas “como era em uma data” ou distinção entre tempo válido e tempo de transação.

Evidências: `database/01_schema.sql` e `database/03_routines.sql`.

## 6. Tipos de dados complexos

- **Parcial — dados textuais:** títulos, descrições e nomes são armazenados e pesquisados como texto.
- **Não coberto — dados semiestruturados, aninhados, RDF, orientação a objetos e dados espaciais:** o modelo não implementa JSON/XML aninhado, RDF, tipos espaciais ou persistência orientada a objetos. Valores de resposta JSON da API são formato de transporte, não um modelo persistido semiestruturado.

Evidências: `database/01_schema.sql` e `app.py`.

## 7. Sistemas de banco de dados

- **Coberto — aplicação, propósito, visão e arquitetura:** o banco mantém o catálogo; views e views materializadas oferecem visões derivadas; a arquitetura web/API/PostgreSQL está descrita em [`GUIA_TECNICO.md`](./GUIA_TECNICO.md).
- **Parcial — usuários e administradores:** `database/06_acessos.sql` exemplifica uma role de leitura, mas não há gestão de usuários na aplicação nem manual de administração operacional.
- **Não coberto — história dos bancos de dados:** o projeto não apresenta conteúdo histórico sobre SGBDs.

## 8. Bancos de dados relacionais

- **Coberto — estrutura, esquema e chaves:** tabelas, colunas, PKs, FKs e chaves compostas estão implementadas no esquema PostgreSQL.
- **Parcial — álgebra relacional:** junções e operações de conjunto aparecem em SQL; não há uma camada ou notação independente de álgebra relacional.
- **Não coberto — link de acesso como tópico conceitual:** a conexão técnica existe via ODBC, mas o projeto não implementa um portal de acesso ou material de estudo separado sobre “link de acesso”.

Evidências: `database/01_schema.sql`, `database/05_consultas.sql` e `app.py`.

## 9. Linguagem SQL — fundamentos

- **Coberto — DDL:** scripts criam tabelas, índices, views e rotinas.
- **Coberto — DML e consultas básicas:** scripts e API inserem, atualizam, removem e consultam dados.
- **Parcial — DCL:** há um script opcional de role e permissões de leitura; a administração de privilégios não é integrada à interface.
- **Coberto — estrutura básica de consultas:** `SELECT`, filtros, ordenação e parâmetros são usados no projeto.

Evidências: `database/01_schema.sql` a `database/06_acessos.sql` e `app.py`.

## 10. SQL — operações e consultas

- **Coberto — operações adicionais e operações de conjunto:** há filtros, `UNION`, `UNION ALL`, `INTERSECT` e `EXCEPT`.
- **Coberto — valores nulos:** franquias opcionais, `LEFT JOIN`, `COALESCE` e filtros sobre relações opcionais tratam `NULL`.
- **Coberto — agregações e subconsultas aninhadas:** exemplos usam contagem, média, soma, `GROUP BY`, `HAVING`, `EXISTS`, `ALL` e `SOME`.
- **Coberto — modificação de dados:** CRUD da API e scripts de carga modificam registros.

Evidências: `database/05_consultas.sql`, `app.py` e `Interface/js/app.js`.

## 11. SQL estruturada

- **Coberto — junções naturais e externas:** scripts mostram `NATURAL JOIN`, `LEFT`, `RIGHT` e `FULL OUTER JOIN`; o laboratório permite configurar junções entre relações ligadas.
- **Coberto — definição e uso de views:** views de catálogo, preços e resumos são criadas e consultadas.
- **Coberto — views materializadas:** há views materializadas para métricas e uma procedure de atualização.
- **Parcial — atualização de uma view:** as views materializadas podem ser atualizadas/refrescadas; não há fluxo geral para modificar dados através de uma view.

Evidências: `database/04_views.sql`, `database/05_consultas.sql` e a opção de junções do Laboratório SQL.

## 12. Transações e integridade

- **Coberto — transações e restrições de integridade:** a API confirma ou reverte alterações relacionadas em transação; o esquema usa `NOT NULL`, `CHECK`, `UNIQUE`, PKs e FKs.
- **Coberto — esquemas, tipos e índices SQL:** tipos relacionais e índices estão definidos nos scripts de esquema.

Evidências: `database/01_schema.sql`, `app.py` e `tests/test_app.py`.

## 13. SQL avançada — integração com aplicações

- **Coberto — acesso SQL via aplicação e ODBC:** a API Python usa `pyodbc` com driver PostgreSQL Unicode.
- **Coberto — prevenção básica de injeção:** valores são enviados como parâmetros preparados; nomes de tabela e tipos de junção do laboratório vêm de listas permitidas no servidor.
- **Parcial — SQL embutido:** a aplicação executa instruções SQL no código Python, mas não usa uma linguagem de SQL embutido dedicada.
- **Não coberto — JDBC e SQLJ:** não há integração Java. Nota: ODBC significa *Open Database Connectivity*.

Evidências: `app.py`, `requirements.txt` e `GUIA_TECNICO.md`.

## 14. SQL avançada — programação

- **Coberto — funções e procedimentos:** funções de pesquisa/contagem e procedures de atualização estão implementadas.
- **Coberto — linguagem procedural e gatilhos:** rotinas PL/pgSQL normalizam registros e registram exclusões.
- **Coberto — consultas recursivas:** uma CTE recursiva demonstra a série de anos com lançamentos.
- **Coberto — agregações:** consultas usam agregações simples, funções de janela, `ROLLUP` e `CUBE`.
- **Não coberto — processamento de eventos além dos triggers:** não há fila, processamento assíncrono ou subsistema de eventos.

Evidências: `database/03_routines.sql`, `database/04_views.sql`, `database/05_consultas.sql` e `app.py`.

## Resumo

O foco mais forte do projeto é o banco relacional PostgreSQL integrado a uma aplicação: DDL/DML, integridade, junções, agregações, views, rotinas, triggers, consultas recursivas e acesso por ODBC estão implementados. Data warehouse/ETL, MER estendido, temporalidade completa, normalização formal, RDF/espacial, JDBC/SQLJ e administração avançada permanecem fora do escopo atual.
