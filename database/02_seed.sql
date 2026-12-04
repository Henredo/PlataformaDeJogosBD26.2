SET client_encoding TO 'UTF8';
-- Dados demonstrativos; podem ser executados mais de uma vez.
SET search_path TO public;

INSERT INTO publicadora (nome, pais, site) VALUES
    ('Team Cherry', 'Austrália', 'https://www.teamcherry.com.au'),
    ('SEGA', 'Japão', 'https://www.sega.com'),
    ('Devolver Digital', 'Estados Unidos', 'https://www.devolverdigital.com'),
    ('Nintendo', 'Japão', 'https://www.nintendo.com')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO franquia (nome) VALUES
    ('Hollow Knight'),
    ('Warhammer'),
    ('The Legend of Zelda')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO desenvolvedora (nome, pais, site) VALUES
    ('Team Cherry', 'Austrália', 'https://www.teamcherry.com.au'),
    ('Creative Assembly', 'Reino Unido', 'https://www.creative-assembly.com'),
    ('Feral Interactive', 'Reino Unido', 'https://www.feralinteractive.com'),
    ('Massive Monster', 'Canadá', 'https://massivemonster.co'),
    ('Nintendo EPD', 'Japão', 'https://www.nintendo.com')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO categoria (nome_categoria, descricao) VALUES
    ('Ação', 'Jogos com foco em combate, reflexos e movimento.'),
    ('Aventura', 'Exploração, narrativa e descoberta.'),
    ('Estratégia', 'Jogos focados em planejamento e tomada de decisões.'),
    ('Fantasia', 'Mundos e histórias com elementos fantásticos.'),
    ('Indie', 'Jogos desenvolvidos por estúdios independentes.'),
    ('Plataforma', 'Jogos centrados em saltos e navegação por plataformas.')
ON CONFLICT (nome_categoria) DO NOTHING;

INSERT INTO jogo
    (titulo, preco, data_lancamento, descricao, classificacao, id_publicadora, id_franquia)
SELECT v.titulo, v.preco, v.lancamento::DATE, v.descricao, v.classificacao,
       p.id_publicadora, f.id_franquia
FROM (VALUES
    ('Hollow Knight', 46.99, '2017-02-24', 'Explore um vasto reino subterrâneo em uma aventura de ação desenhada à mão.', '10', 'Team Cherry', 'Hollow Knight'),
    ('Total War: WARHAMMER III', 249.90, '2022-02-17', 'A conclusão épica da trilogia de estratégia Total War: WARHAMMER.', '12', 'SEGA', 'Warhammer'),
    ('Cult of the Lamb', 89.90, '2022-08-11', 'Construa um culto em uma terra de falsos profetas.', '12', 'Devolver Digital', NULL),
    ('The Legend of Zelda: Breath of the Wild', 299.00, '2017-03-03', 'Explore um mundo aberto e descubra os segredos de Hyrule.', '10', 'Nintendo', 'The Legend of Zelda')
) AS v(titulo, preco, lancamento, descricao, classificacao, publicadora, franquia)
JOIN publicadora p ON p.nome = v.publicadora
LEFT JOIN franquia f ON f.nome = v.franquia
WHERE NOT EXISTS (SELECT 1 FROM jogo j WHERE j.titulo = v.titulo);

INSERT INTO jogo_categoria (id_jogo, id_categoria)
SELECT j.id_jogo, c.id_categoria
FROM (VALUES
    ('Hollow Knight', 'Ação'), ('Hollow Knight', 'Aventura'), ('Hollow Knight', 'Indie'), ('Hollow Knight', 'Plataforma'),
    ('Total War: WARHAMMER III', 'Estratégia'), ('Total War: WARHAMMER III', 'Fantasia'),
    ('Cult of the Lamb', 'Ação'), ('Cult of the Lamb', 'Indie'),
    ('The Legend of Zelda: Breath of the Wild', 'Aventura'), ('The Legend of Zelda: Breath of the Wild', 'Ação')
) AS v(titulo, categoria)
JOIN jogo j ON j.titulo = v.titulo
JOIN categoria c ON c.nome_categoria = v.categoria
ON CONFLICT DO NOTHING;

INSERT INTO jogo_desenvolvedora (id_jogo, id_desenvolvedora)
SELECT j.id_jogo, d.id_desenvolvedora
FROM (VALUES
    ('Hollow Knight', 'Team Cherry'),
    ('Total War: WARHAMMER III', 'Creative Assembly'),
    ('Total War: WARHAMMER III', 'Feral Interactive'),
    ('Cult of the Lamb', 'Massive Monster'),
    ('The Legend of Zelda: Breath of the Wild', 'Nintendo EPD')
) AS v(titulo, desenvolvedora)
JOIN jogo j ON j.titulo = v.titulo
JOIN desenvolvedora d ON d.nome = v.desenvolvedora
ON CONFLICT DO NOTHING;

INSERT INTO preco_regional (id_jogo, pais, moeda, preco)
SELECT j.id_jogo, v.pais, v.moeda, v.preco
FROM (VALUES
    ('Hollow Knight', 'BR', 'BRL', 46.99),
    ('Hollow Knight', 'US', 'USD', 14.99),
    ('Total War: WARHAMMER III', 'BR', 'BRL', 249.90),
    ('Total War: WARHAMMER III', 'US', 'USD', 59.99),
    ('Cult of the Lamb', 'BR', 'BRL', 89.90),
    ('The Legend of Zelda: Breath of the Wild', 'JP', 'JPY', 7678.00)
) AS v(titulo, pais, moeda, preco)
JOIN jogo j ON j.titulo = v.titulo
ON CONFLICT (id_jogo, pais) DO UPDATE
SET moeda = EXCLUDED.moeda, preco = EXCLUDED.preco;

