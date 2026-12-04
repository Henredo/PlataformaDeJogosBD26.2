> [!SUMMARY] Sumário
>    - [[PlataformaOfc#Informações do Grupo e Objetivo|Informações do Grupo e Objetivo]]
>    - [[PlataformaOfc#Conceitos Fundamentais de Banco de Dados Relacionais|Conceitos Fundamentais de Banco de Dados Relacionais]]
>    - [[PlataformaOfc#Utilizando PostgreSQL no Terminal (psql)|Utilizando PostgreSQL no Terminal (psql)]]
>    - [[PlataformaOfc#Definição do Esquema e DDL (Data Definition Language)|Definição do Esquema e DDL (Data Definition Language)]]
>    - [[PlataformaOfc#Controle de Acesso com DCL (Data Control Language)|Controle de Acesso com DCL (Data Control Language)]]
>    - [[PlataformaOfc#Manipulação e Povoamento de Dados com DML|Manipulação e Povoamento de Dados com DML]]
>    - [[PlataformaOfc#Consultas Estruturadas (DQL) e Operações Avançadas|Consultas Estruturadas (DQL) e Operações Avançadas]]
>    - [[PlataformaOfc#Visões e Visões Materializadas|Visões e Visões Materializadas]]
>    - [[PlataformaOfc#Controle Transacional (Propriedades ACID)|Controle Transacional (Propriedades ACID)]]
>    - [[PlataformaOfc#Programabilidade: Funções, Procedimentos, Triggers e Recursão|Programabilidade: Funções, Procedimentos, Triggers e Recursão]]
>    - [[PlataformaOfc#Integração com Aplicação e Conectividade ODBC|Integração com Aplicação e Conectividade ODBC]]
>    - [[PlataformaOfc#Compilado de Scripts|Compilado de Scripts]]

## Informações do Grupo e Objetivo

### Grupo 4
- Henry Monteiro
- Raul Ramalho
- Luiz Mantovani

### Objetivo
Este documento descreve todo o processo técnico de criação, estruturação, manipulação e consulta do banco de dados para a matéria de Banco de Dados. Ele centraliza os scripts executáveis do projeto e detalha todos os conceitos e comandos cobrados na avaliação prática e na arguição individual do professor.

---

## Utilizando PostgreSQL no Terminal (psql)

1. **Acessar o SGBD no terminal**:
   `psql -U postgres`

2. **Listar bancos de dados existentes**:
   `\l`
3. **Conectar a um banco específico**:
   `\c plataforma_jogos`
4. **Listar relações/tabelas da base ativa**:
   `\d`
---

## Definição do Esquema e DDL (Data Definition Language)

### Criando a Base de Dados
```sql
CREATE DATABASE plataforma_jogos;
````
### Criando Tabelas e Restrições de Integridade
```SQL
CREATE TABLE publicadora (
    id_publicadora INT PRIMARY KEY NOT NULL,
    nome VARCHAR(100) NOT NULL,
    pais VARCHAR(50),
    site VARCHAR(150)
);

CREATE TABLE franquia (
    id_franquia INT PRIMARY KEY NOT NULL,
    nome VARCHAR(150) NOT NULL
);

CREATE TABLE jogo (
    id_jogo INT PRIMARY KEY NOT NULL,
    titulo VARCHAR(150) NOT NULL,
    preco DECIMAL(10,2) NOT NULL CHECK (preco >= 0),
    data_lancamento DATE NOT NULL,
    descricao TEXT,
    classificacao VARCHAR(10),
    id_publicadora INT NOT NULL,
    id_franquia INT,
    data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(id_publicadora) REFERENCES publicadora(id_publicadora),
    FOREIGN KEY(id_franquia) REFERENCES franquia(id_franquia)
);

CREATE TABLE desenvolvedora (
    id_desenvolvedora INT PRIMARY KEY NOT NULL,
    nome VARCHAR(100) NOT NULL,
    pais VARCHAR(50),
    site VARCHAR(150)
);

CREATE TABLE categoria (
    id_categoria INT PRIMARY KEY NOT NULL,
    nome_categoria VARCHAR(40) NOT NULL,
    descricao TEXT
);

CREATE TABLE jogo_categoria (
    id_jogo INT NOT NULL,
    id_categoria INT NOT NULL,
    PRIMARY KEY(id_jogo, id_categoria),
    FOREIGN KEY(id_jogo) REFERENCES jogo(id_jogo),
    FOREIGN KEY(id_categoria) REFERENCES categoria(id_categoria)
);

CREATE TABLE jogo_desenvolvedora (
    id_jogo INT NOT NULL,
    id_desenvolvedora INT NOT NULL,
    PRIMARY KEY(id_jogo, id_desenvolvedora),
    FOREIGN KEY(id_jogo) REFERENCES jogo(id_jogo),
    FOREIGN KEY(id_desenvolvedora) REFERENCES desenvolvedora(id_desenvolvedora)
);

CREATE TABLE preco_regional (
    id_jogo INT NOT NULL,
    pais CHAR(2) NOT NULL,
    moeda VARCHAR(3) NOT NULL,
    preco DECIMAL(10,2) NOT NULL CHECK (preco != 0),
    PRIMARY KEY(id_jogo, pais),
    FOREIGN KEY(id_jogo) REFERENCES jogo(id_jogo)
);
```

### Comandos de Alteração Estrutural, Remoção e Índices
```SQL
ALTER TABLE publicadora ADD COLUMN email_suporte VARCHAR(100);

CREATE INDEX idx_jogo_titulo ON jogo(titulo);
```

```postgresql
ALTER TABLE publicadora DROP COLUMN email_suporte;
```
## Controle de Acesso com DCL (Data Control Language)
```SQL
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO grupo_alunos;

REVOKE DELETE ON jogo FROM grupo_alunos;
```

## Manipulação e Povoamento de Dados com DML

### Adicionando [Hollow Knight](https://steamdb.info/app/367520/)
```SQL
INSERT INTO publicadora(id_publicadora, nome, pais) VALUES (1, 'Team Cherry', 'AU');

INSERT INTO franquia(id_franquia, nome) VALUES (1, 'Hollow Knight');

INSERT INTO jogo(id_jogo, titulo, preco, data_lancamento, descricao, classificacao, id_publicadora, id_franquia) 
VALUES (1, 'hollow_knight', 20.00, '2017-02-24', 'Grubies', '6', 1, 1);

INSERT INTO desenvolvedora(id_desenvolvedora, nome) VALUES (1, 'Team Cherry');

INSERT INTO jogo_desenvolvedora(id_jogo, id_desenvolvedora) VALUES (1, 1);

INSERT INTO categoria(id_categoria, nome_categoria, descricao) VALUES 
(1, 'Metroidvania', 'Metroidvania is a sub-genre of action-adventure games...'),
(2, 'Platformer', 'Platformer is a genre of video games where the player character...'),
(3, 'Souls_like', 'These games typically feature challenging combat mechanics...');

INSERT INTO jogo_categoria(id_jogo, id_categoria) VALUES (1, 1), (1, 2), (1, 3);

INSERT INTO preco_regional(id_jogo, pais, moeda, preco) VALUES 
(1, 'BR', 'BRL', 46.99),
(1, 'EU', 'EUR', 87.55),
(1, 'US', 'USD', 77.67);

UPDATE jogo SET preco = (SELECT AVG(preco) FROM preco_regional WHERE id_jogo = 1) WHERE id_jogo = 1;
```

### Adicionando [Total War: WARHAMMER III](https://steamdb.info/app/1142710/charts/)
```SQL
INSERT INTO publicadora(id_publicadora, nome, pais) VALUES (2, 'SEGA', 'JP');

INSERT INTO franquia(id_franquia, nome) VALUES (2, 'Warhammer');

INSERT INTO jogo(id_jogo, titulo, preco, data_lancamento, descricao, classificacao, id_publicadora, id_franquia) 
VALUES (2, 'Total War: WARHAMMER III', 249.90, '2022-02-17', 'The cataclysmic conclusion to the Total War trilogy...', '12', 2, 2);

INSERT INTO desenvolvedora(id_desenvolvedora, nome) VALUES 
(2, 'CREATIVE ASSEMBLY'),
(3, 'Feral Interactive');

INSERT INTO jogo_desenvolvedora(id_jogo, id_desenvolvedora) VALUES (2, 2), (2, 3);

INSERT INTO categoria(id_categoria, nome_categoria, descricao) VALUES 
(4, 'Strategy', 'These games often require players to think critically...'),
(5, 'Baseado_em_turnos', 'Turn-Based Strategy games are a genre of strategy...'),
(6, 'Fantasia', 'The Fantasy genre encompasses imaginary worlds...');

INSERT INTO jogo_categoria(id_jogo, id_categoria) VALUES (2, 4), (2, 5), (2, 6);

INSERT INTO preco_regional(id_jogo, pais, moeda, preco) VALUES 
(2, 'BR', 'BRL', 249.99),
(2, 'EU', 'EUR', 355.14),
(2, 'US', 'USD', 310.85);

UPDATE jogo SET preco = (SELECT AVG(preco) FROM preco_regional WHERE id_jogo = 2) WHERE id_jogo = 2;
```

### Exclusão de Registros (DELETE)
```SQL
DELETE FROM preco_regional WHERE pais = 'XX';
```

## Consultas Estruturadas (DQL) e Operações Avançadas

### Seleção Básica, Aliases, Busca de Padrões e Intervalos
```SQL
SELECT ALL * FROM jogo;

SELECT DISTINCT pais AS codigo_pais FROM preco_regional;

SELECT titulo, preco FROM jogo WHERE titulo LIKE '%WARHAMMER%';

SELECT titulo, preco FROM jogo WHERE preco BETWEEN 20.00 AND 300.00;

SELECT titulo, preco FROM jogo ORDER BY preco DESC;
```

### Tratamento de Valores Nulos (IS NULL e IS NOT NULL)
```SQL
SELECT titulo FROM jogo WHERE id_franquia IS NULL;

SELECT titulo FROM jogo WHERE id_franquia IS NOT NULL;
```

### Funções Agregadas, Agrupamento e Filtragem (AVG, MIN, MAX, SUM, COUNT, GROUP BY, HAVING)
```SQL
SELECT 
    moeda,
    COUNT(*) AS quantidade,
    AVG(preco) AS media_preco,
    MIN(preco) AS menor_preco,
    MAX(preco) AS maior_preco,
    SUM(preco) AS soma_total
FROM preco_regional
GROUP BY moeda
HAVING AVG(preco) > 50.00;
```

### Expressões de Junção (INNER, NATURAL, LEFT, RIGHT, FULL OUTER JOIN)
```SQL
SELECT j.titulo, p.nome AS publicadora 
FROM jogo j 
INNER JOIN publicadora p ON j.id_publicadora = p.id_publicadora;

SELECT titulo, nome FROM jogo NATURAL JOIN franquia;

SELECT j.titulo, f.nome AS franquia 
FROM jogo j 
LEFT OUTER JOIN franquia f ON j.id_franquia = f.id_franquia;

SELECT j.titulo, p.nome AS publicadora 
FROM jogo j 
RIGHT OUTER JOIN publicadora p ON j.id_publicadora = p.id_publicadora;

SELECT j.titulo, f.nome AS franquia 
FROM jogo j 
FULL OUTER JOIN franquia f ON j.id_franquia = f.id_franquia;
```

### Operações de Conjunto (UNION, UNION ALL, INTERSECT, EXCEPT)
```SQL
SELECT nome FROM publicadora
UNION
SELECT nome FROM desenvolvedora;

SELECT nome FROM publicadora
UNION ALL
SELECT nome FROM desenvolvedora;

SELECT nome FROM publicadora
INTERSECT
SELECT nome FROM desenvolvedora;

SELECT nome FROM publicadora
EXCEPT
SELECT nome FROM desenvolvedora;
```

### Subconsultas Aninhadas (IN, SOME, ALL, EXISTS)
```SQL
SELECT titulo FROM jogo 
WHERE id_jogo IN (SELECT id_jogo FROM preco_regional WHERE moeda = 'BRL');

SELECT titulo, preco FROM jogo 
WHERE preco > SOME (SELECT preco FROM preco_regional WHERE moeda = 'USD');

SELECT titulo, preco FROM jogo 
WHERE preco >= ALL (SELECT preco FROM preco_regional);

SELECT j.titulo FROM jogo j 
WHERE EXISTS (SELECT 1 FROM jogo_categoria jc WHERE jc.id_jogo = j.id_jogo);
```

### Agregações Avançadas e Funções de Janela
```SQL
SELECT 
    id_jogo,
    pais,
    moeda,
    preco,
    AVG(preco) OVER (PARTITION BY moeda) AS media_por_moeda
FROM preco_regional;
```

## Visões e Visões Materializadas


```SQL
CREATE VIEW jogo_brasil (Jogo, Preço_em_real) AS 
SELECT jogo.titulo, pbr.preco 
FROM jogo 
JOIN preco_regional pbr ON jogo.id_jogo = pbr.id_jogo 
WHERE pbr.pais = 'BR' 
ORDER BY pbr.preco ASC;

CREATE MATERIALIZED VIEW mv_resumo_precos AS
SELECT id_jogo, AVG(preco) AS media_preco
FROM preco_regional
GROUP BY id_jogo;

REFRESH MATERIALIZED VIEW mv_resumo_precos;
```

## Controle Transacional (Propriedades ACID)



```SQL
BEGIN;

INSERT INTO publicadora(id_publicadora, nome, pais) VALUES (3, 'Devolver Digital', 'US');
INSERT INTO jogo(id_jogo, titulo, preco, data_lancamento, id_publicadora) 
VALUES (3, 'Cult of the Lamb', 89.90, '2022-08-11', 3);

COMMIT;
```

## Programabilidade: Funções, Procedimentos, Triggers e Recursão

### Função Armazenada (CREATE FUNCTION)
```SQL
CREATE OR REPLACE FUNCTION fn_calcular_media_jogo(p_id_jogo INT) 
RETURNS DECIMAL(10,2) AS $$
DECLARE
    v_media DECIMAL(10,2);
BEGIN
    SELECT AVG(preco) INTO v_media FROM preco_regional WHERE id_jogo = p_id_jogo;
    RETURN COALESCE(v_media, 0.00);
END;
$$ LANGUAGE plpgsql;
```

### Procedimento Armazenado (CREATE PROCEDURE)
```SQL
CREATE OR REPLACE PROCEDURE pr_atualizar_precos_base()
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE jogo j
    SET preco = fn_calcular_media_jogo(j.id_jogo);
END;
$$;
```

### Gatilhos (Triggers) e Funções de Disparo
Alterado para usar preço regional
```SQL
CREATE OR REPLACE FUNCTION fn_trg_validar_preco()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.preco < 0 THEN
        RAISE EXCEPTION 'O preço do jogo não pode ser um valor negativo.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validar_preco_regional
BEFORE INSERT OR UPDATE ON preco_regional
FOR EACH ROW
EXECUTE FUNCTION fn_trg_validar_preco();
```

### Consultas Recursivas (WITH RECURSIVE)
```SQL
WITH RECURSIVE hierarquia_categorias AS (
    SELECT id_categoria, nome_categoria, 1 AS nivel
    FROM categoria
    WHERE id_categoria = 1
    UNION ALL
    SELECT c.id_categoria, c.nome_categoria, hc.nivel + 1
    FROM categoria c
    JOIN hierarquia_categorias hc ON c.id_categoria = hc.id_categoria + 1
    WHERE hc.nivel < 3
)
SELECT * FROM hierarquia_categorias;
```

## Integração com Aplicação e Conectividade ODBC

- **Fluxo de Conexão e Execução na Aplicação**:
    
    - **Connect / Connection**: Abertura de sessão com a base de dados via drivers apropriados.
        
    - **Execute Query**: Envio das consultas SQL construídas na aplicação para o SGBD.
        
    - **Result Set**: Estrutura contendo as tuplas retornadas e iteradas pelo código.
        
- **Interfaces e Mecanismos de Conexão**:
    
    - **ODBC (Object DataBase Connector)**: API padrão C/C++ independente de linguagem e SGBD para acesso via driver.
        
    - **Injeção de SQL e Prepared Statements**: Prevenção de vulnerabilidades separando comandos SQL de parâmetros do usuário por meio de instâncias preparadas (_Prepared Statements_).
        
    - **SQLJ e SQL Embarcado**: Uso de instrução SQL direta no código-fonte tratado por pré-compiladores (`EXEC SQL ...`).
        

## Compilado de Scripts

O arquivo compilado com todos os scripts para recriação integral do banco de dados e execução do povoamento encontra-se disponível no repositório GitHub do projeto: https://github.com/Henredo/PlataformaDeJogosBD26.2/blob/main/Compilado%20de%20scripts.md