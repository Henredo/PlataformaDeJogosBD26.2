SET client_encoding TO 'UTF8';
-- Exemplos de consultas do catálogo (PostgreSQL).
SET search_path TO public;

-- Pesquisa textual. Em uma aplicação, substitua o literal por um parâmetro preparado.
SELECT * FROM vw_catalogo_jogos
WHERE titulo ILIKE '%Hollow%'
ORDER BY titulo;

-- JOINs: jogos com publicadora e franquia opcional.
SELECT j.titulo, p.nome AS publicadora, f.nome AS franquia
FROM jogo j
JOIN publicadora p USING (id_publicadora)
LEFT JOIN franquia f USING (id_franquia)
ORDER BY j.titulo;

-- Distribuição e estatísticas de preço por moeda.
SELECT moeda, COUNT(*) AS ofertas, AVG(preco) AS media,
       MIN(preco) AS menor, MAX(preco) AS maior, SUM(preco) AS soma
FROM preco_regional
GROUP BY moeda
HAVING AVG(preco) > 0
ORDER BY moeda;

-- Jogos com preço regional em BRL; função EXISTS evita linhas duplicadas.
SELECT j.titulo, j.preco
FROM jogo j
WHERE EXISTS (
    SELECT 1 FROM preco_regional pr
    WHERE pr.id_jogo = j.id_jogo AND pr.moeda = 'BRL'
);

-- UNION / INTERSECT / EXCEPT para comparar nomes de editoras e estúdios.
SELECT nome FROM publicadora
UNION
SELECT nome FROM desenvolvedora;

SELECT nome FROM publicadora
INTERSECT
SELECT nome FROM desenvolvedora;

SELECT nome FROM publicadora
EXCEPT
SELECT nome FROM desenvolvedora;

-- Jogos e categorias relacionados, incluindo registros ainda não associados.
SELECT j.titulo, c.nome_categoria
FROM jogo j
FULL OUTER JOIN jogo_categoria jc ON jc.id_jogo = j.id_jogo
FULL OUTER JOIN categoria c ON c.id_categoria = jc.id_categoria;

-- Quantificadores ANY/SOME e ALL sobre ofertas regionais.
SELECT titulo, preco
FROM jogo
WHERE preco > ANY (SELECT preco FROM preco_regional WHERE moeda = 'BRL');

SELECT titulo, preco
FROM jogo
WHERE preco >= ALL (SELECT preco FROM preco_regional WHERE moeda = 'BRL');

-- Funções de janela: preço médio regional por moeda.
SELECT id_jogo, pais, moeda, preco,
       ROUND(AVG(preco) OVER (PARTITION BY moeda), 2) AS media_moeda,
       RANK() OVER (PARTITION BY moeda ORDER BY preco) AS ranking_preco
FROM preco_regional;

-- CTE recursiva de lançamento por ano; gera os anos presentes no catálogo.
WITH RECURSIVE anos(ano) AS (
    SELECT MIN(EXTRACT(YEAR FROM data_lancamento)::INTEGER) FROM jogo
    UNION ALL
    SELECT ano + 1 FROM anos
    WHERE ano < (SELECT MAX(EXTRACT(YEAR FROM data_lancamento)::INTEGER) FROM jogo)
)
SELECT anos.ano, COUNT(j.id_jogo) AS jogos_lancados
FROM anos
LEFT JOIN jogo j ON EXTRACT(YEAR FROM j.data_lancamento)::INTEGER = anos.ano
GROUP BY anos.ano
ORDER BY anos.ano;

-- Atualização de estatísticas materializadas após alterações.
CALL pr_atualizar_relatorios();

