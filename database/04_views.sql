SET client_encoding TO 'UTF8';
SET search_path TO public;

CREATE OR REPLACE VIEW vw_catalogo_jogos AS
SELECT
    j.id_jogo,
    j.titulo,
    j.preco,
    j.data_lancamento,
    j.descricao,
    j.classificacao,
    j.data_cadastro,
    p.id_publicadora,
    p.nome AS publicadora,
    f.id_franquia,
    f.nome AS franquia,
    COALESCE((
        SELECT STRING_AGG(c.nome_categoria, ', ' ORDER BY c.nome_categoria)
        FROM jogo_categoria jc
        JOIN categoria c ON c.id_categoria = jc.id_categoria
        WHERE jc.id_jogo = j.id_jogo
    ), '') AS categorias,
    COALESCE((
        SELECT STRING_AGG(d.nome, ', ' ORDER BY d.nome)
        FROM jogo_desenvolvedora jd
        JOIN desenvolvedora d ON d.id_desenvolvedora = jd.id_desenvolvedora
        WHERE jd.id_jogo = j.id_jogo
    ), '') AS desenvolvedoras
FROM jogo j
JOIN publicadora p ON p.id_publicadora = j.id_publicadora
LEFT JOIN franquia f ON f.id_franquia = j.id_franquia;

CREATE OR REPLACE VIEW vw_resumo_categorias AS
SELECT c.id_categoria, c.nome_categoria, c.descricao,
       COUNT(jc.id_jogo) AS quantidade_jogos,
       ROUND(AVG(j.preco), 2) AS preco_medio
FROM categoria c
LEFT JOIN jogo_categoria jc ON jc.id_categoria = c.id_categoria
LEFT JOIN jogo j ON j.id_jogo = jc.id_jogo
GROUP BY c.id_categoria, c.nome_categoria, c.descricao;

CREATE OR REPLACE VIEW vw_precos_regionais AS
SELECT j.id_jogo, j.titulo, pr.pais, pr.moeda, pr.preco
FROM jogo j
JOIN preco_regional pr ON pr.id_jogo = j.id_jogo;

CREATE OR REPLACE VIEW vw_jogos_sem_categoria AS
SELECT j.id_jogo, j.titulo, j.data_lancamento
FROM jogo j
WHERE NOT EXISTS (SELECT 1 FROM jogo_categoria jc WHERE jc.id_jogo = j.id_jogo);

CREATE OR REPLACE VIEW vw_jogos_por_desenvolvedora AS
SELECT d.id_desenvolvedora, d.nome AS desenvolvedora,
       COUNT(jd.id_jogo) AS quantidade_jogos,
       COALESCE(ROUND(AVG(j.preco), 2), 0) AS preco_medio
FROM desenvolvedora d
LEFT JOIN jogo_desenvolvedora jd ON jd.id_desenvolvedora = d.id_desenvolvedora
LEFT JOIN jogo j ON j.id_jogo = jd.id_jogo
GROUP BY d.id_desenvolvedora, d.nome;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_estatisticas_catalogo AS
SELECT COUNT(*) AS total_jogos,
       ROUND(COALESCE(AVG(preco), 0), 2) AS preco_medio,
       MIN(preco) AS menor_preco,
       MAX(preco) AS maior_preco,
       MIN(data_lancamento) AS lancamento_mais_antigo,
       MAX(data_lancamento) AS lancamento_mais_recente
FROM jogo;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_jogos_por_categoria AS
SELECT c.id_categoria, c.nome_categoria, COUNT(jc.id_jogo) AS quantidade_jogos,
       ROUND(COALESCE(AVG(j.preco), 0), 2) AS preco_medio
FROM categoria c
LEFT JOIN jogo_categoria jc ON jc.id_categoria = c.id_categoria
LEFT JOIN jogo j ON j.id_jogo = jc.id_jogo
GROUP BY c.id_categoria, c.nome_categoria;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_jogos_por_categoria_id
    ON mv_jogos_por_categoria (id_categoria);

CREATE OR REPLACE PROCEDURE pr_atualizar_relatorios()
LANGUAGE plpgsql
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW mv_estatisticas_catalogo;
    REFRESH MATERIALIZED VIEW mv_jogos_por_categoria;
END;
$$;

