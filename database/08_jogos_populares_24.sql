SET client_encoding TO 'UTF8';
SET search_path TO public;

-- Dados de teste adicionais: 24 jogos populares e suas relações.
-- Reexecutável: entidades usam ON CONFLICT e jogos são ignorados por título existente.

INSERT INTO publicadora (nome, pais, site) VALUES
    ('Bandai Namco Entertainment', 'Japan', 'https://www.bandainamcoent.com'),
    ('Supergiant Games', 'United States', 'https://www.supergiantgames.com'),
    ('ConcernedApe', 'United States', 'https://www.stardewvalley.net'),
    ('Maddy Makes Games', 'Canada', 'https://www.maddymakesgames.com'),
    ('505 Games', 'Italy', 'https://www.505games.com'),
    ('Mojang Studios', 'Sweden', 'https://www.minecraft.net'),
    ('CD Projekt', 'Poland', 'https://www.cdprojekt.com'),
    ('Rockstar Games', 'United States', 'https://www.rockstargames.com'),
    ('Larian Studios', 'Belgium', 'https://larian.com'),
    ('Valve', 'United States', 'https://www.valvesoftware.com'),
    ('Sony Interactive Entertainment', 'Japan', 'https://www.playstation.com'),
    ('Capcom', 'Japan', 'https://www.capcom.com'),
    ('Activision', 'United States', 'https://www.activision.com'),
    ('Bethesda Softworks', 'United States', 'https://bethesda.net'),
    ('Square Enix', 'Japan', 'https://www.square-enix.com'),
    ('Atlus', 'Japan', 'https://www.atlus.com'),
    ('Innersloth', 'United States', 'https://www.innersloth.com'),
    ('Re-Logic', 'United States', 'https://re-logic.com'),
    ('Nintendo', 'Japan', 'https://www.nintendo.com')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO franquia (nome) VALUES
    ('Minecraft'), ('The Witcher'), ('Cyberpunk'), ('Red Dead Redemption'),
    ('Grand Theft Auto'), ('Baldur''s Gate'), ('Portal'), ('Half-Life'),
    ('Counter-Strike'), ('God of War'), ('Marvel''s Spider-Man'),
    ('Resident Evil'), ('Dark Souls'), ('DOOM'), ('Final Fantasy VII'),
    ('Persona'), ('Super Mario')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO desenvolvedora (nome, pais, site) VALUES
    ('FromSoftware', 'Japan', 'https://www.fromsoftware.jp'),
    ('Re-Logic', 'United States', 'https://re-logic.com'),
    ('Mojang Studios', 'Sweden', 'https://www.minecraft.net'),
    ('CD Projekt Red', 'Poland', 'https://www.cdprojektred.com'),
    ('Rockstar Studios', 'United States', 'https://www.rockstargames.com'),
    ('Rockstar North', 'United Kingdom', 'https://www.rockstargames.com'),
    ('Santa Monica Studio', 'United States', 'https://sms.playstation.com'),
    ('Insomniac Games', 'United States', 'https://insomniac.games'),
    ('id Software', 'United States', 'https://www.idsoftware.com'),
    ('Nintendo EPD', 'Japan', 'https://www.nintendo.com'),
    ('Atlus', 'Japan', 'https://www.atlus.com'),
    ('Innersloth', 'United States', 'https://www.innersloth.com'),
    ('ConcernedApe', 'United States', 'https://www.stardewvalley.net'),
    ('Supergiant Games', 'United States', 'https://www.supergiantgames.com'),
    ('Maddy Makes Games', 'Canada', 'https://www.maddymakesgames.com'),
    ('Larian Studios', 'Belgium', 'https://larian.com'),
    ('Valve', 'United States', 'https://www.valvesoftware.com'),
    ('Capcom', 'Japan', 'https://www.capcom.com'),
    ('Square Enix', 'Japan', 'https://www.square-enix.com')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO categoria (nome_categoria, descricao) VALUES
    ('RPG', 'Jogos com progressão de personagens e escolhas de aventura.'),
    ('Aventura', 'Jogos centrados em exploração e narrativa.'),
    ('Indie', 'Jogos publicados ou desenvolvidos por estúdios independentes.'),
    ('Simulação', 'Jogos que simulam atividades, sistemas ou rotinas.'),
    ('Puzzle', 'Jogos baseados em raciocínio e resolução de desafios.'),
    ('Metroidvania', 'Exploração interligada com habilidades que desbloqueiam caminhos.'),
    ('Roguelike', 'Partidas com progressão e desafios gerados ou reorganizados.'),
    ('Mundo Aberto', 'Jogos com ambientes amplos e liberdade de exploração.'),
    ('Sobrevivência', 'Jogos em que recursos e sobrevivência são centrais.'),
    ('Shooter', 'Jogos com combate focado em armas de projéteis.'),
    ('Terror', 'Jogos com atmosfera e temas de horror.'),
    ('Construção', 'Jogos centrados em criação, construção ou gerenciamento.'),
    ('Ação', 'Jogos centrados em combate e desafios de ação.'),
    ('Plataforma', 'Jogos baseados em saltos, obstáculos e exploração de cenários.'),
    ('Estratégia', 'Jogos que priorizam planejamento e tomada de decisões.')
ON CONFLICT (nome_categoria) DO NOTHING;

INSERT INTO jogo
    (titulo, preco, data_lancamento, descricao, classificacao, id_publicadora, id_franquia)
SELECT v.titulo, v.preco, v.lancamento::DATE, v.descricao, v.classificacao,
       p.id_publicadora, f.id_franquia
FROM (VALUES
    ('Elden Ring', 299.90, '2022-02-25', 'Uma aventura de fantasia em um vasto mundo interligado.', '16', 'Bandai Namco Entertainment', NULL),
    ('Hades', 72.99, '2020-09-17', 'Um roguelike de ação ambientado na mitologia grega.', '12', 'Supergiant Games', NULL),
    ('Stardew Valley', 24.99, '2016-02-26', 'Construa uma fazenda e conheça os moradores do vale.', '10', 'ConcernedApe', NULL),
    ('Celeste', 36.99, '2018-01-25', 'Uma jornada de plataforma sobre escalar uma montanha.', '10', 'Maddy Makes Games', NULL),
    ('Terraria', 32.99, '2011-05-16', 'Explore, construa e sobreviva em um mundo 2D aberto.', '10', '505 Games', 'Terraria'),
    ('Minecraft', 99.00, '2011-11-18', 'Explore e construa em mundos feitos de blocos.', '10', 'Mojang Studios', 'Minecraft'),
    ('The Witcher 3: Wild Hunt', 129.99, '2015-05-18', 'Uma aventura de fantasia em busca de uma criança perdida.', '18', 'Bandai Namco Entertainment', 'The Witcher'),
    ('Cyberpunk 2077', 199.90, '2020-12-10', 'Um RPG de ação em uma metrópole futurista.', '18', 'CD Projekt', 'Cyberpunk'),
    ('Red Dead Redemption 2', 249.90, '2018-10-26', 'Uma aventura de faroeste em um mundo aberto.', '18', 'Rockstar Games', 'Red Dead Redemption'),
    ('Grand Theft Auto V', 149.90, '2013-09-17', 'Explore uma cidade aberta em uma história de crime e ação.', '18', 'Rockstar Games', 'Grand Theft Auto'),
    ('Baldur''s Gate 3', 199.99, '2023-08-03', 'Um RPG de fantasia com escolhas e combate por turnos.', '16', 'Larian Studios', 'Baldur''s Gate'),
    ('Portal 2', 32.99, '2011-04-19', 'Resolva desafios usando portais e física.', '10', 'Valve', 'Portal'),
    ('Half-Life 2', 32.99, '2004-11-16', 'Um jogo de ação e ficção científica em primeira pessoa.', '16', 'Valve', 'Half-Life'),
    ('Counter-Strike 2', 0.00, '2023-09-27', 'Um jogo competitivo de tiro em equipes.', '16', 'Valve', 'Counter-Strike'),
    ('God of War', 199.90, '2018-04-20', 'Uma aventura de ação inspirada em mitologias nórdicas.', '18', 'Sony Interactive Entertainment', 'God of War'),
    ('Marvel''s Spider-Man Remastered', 249.90, '2022-08-12', 'Uma aventura de ação de super-herói em Nova York.', '12', 'Sony Interactive Entertainment', 'Marvel''s Spider-Man'),
    ('Resident Evil 4', 249.90, '2023-03-24', 'Uma missão de resgate em uma aventura de horror e ação.', '18', 'Capcom', 'Resident Evil'),
    ('Dark Souls III', 199.90, '2016-04-12', 'Um RPG de ação em um mundo de fantasia sombria.', '16', 'Bandai Namco Entertainment', 'Dark Souls'),
    ('Sekiro: Shadows Die Twice', 199.90, '2019-03-22', 'Uma aventura de ação sobre um shinobi em busca de vingança.', '16', 'Activision', 'Sekiro'),
    ('DOOM Eternal', 149.90, '2020-03-20', 'Um jogo de tiro frenético contra forças demoníacas.', '18', 'Bethesda Softworks', 'DOOM'),
    ('Final Fantasy VII Remake Intergrade', 299.90, '2021-12-16', 'Uma aventura de RPG em uma cidade de ficção científica.', '12', 'Square Enix', 'Final Fantasy VII'),
    ('Persona 5 Royal', 299.90, '2019-10-31', 'Um RPG sobre estudantes que vivem uma identidade dupla.', '16', 'Atlus', 'Persona'),
    ('Super Mario Odyssey', 299.00, '2017-10-27', 'Uma aventura de plataforma em diversos reinos.', 'L', 'Nintendo', 'Super Mario'),
    ('Among Us', 14.99, '2018-06-15', 'Um jogo social de dedução em uma tripulação espacial.', '10', 'Innersloth', NULL)
) AS v(titulo, preco, lancamento, descricao, classificacao, publicadora, franquia)
JOIN publicadora p ON p.nome = v.publicadora
LEFT JOIN franquia f ON f.nome = v.franquia
WHERE NOT EXISTS (SELECT 1 FROM jogo j WHERE j.titulo = v.titulo);

INSERT INTO jogo_categoria (id_jogo, id_categoria)
SELECT j.id_jogo, c.id_categoria
FROM (VALUES
    ('Elden Ring', 'RPG'), ('Elden Ring', 'Mundo Aberto'), ('Elden Ring', 'Aventura'),
    ('Hades', 'Roguelike'), ('Hades', 'Ação'), ('Hades', 'Indie'),
    ('Stardew Valley', 'Simulação'), ('Stardew Valley', 'Indie'), ('Stardew Valley', 'Construção'),
    ('Celeste', 'Plataforma'), ('Celeste', 'Indie'),
    ('Terraria', 'Sobrevivência'), ('Terraria', 'Construção'), ('Terraria', 'Indie'),
    ('Minecraft', 'Sobrevivência'), ('Minecraft', 'Construção'), ('Minecraft', 'Aventura'),
    ('The Witcher 3: Wild Hunt', 'RPG'), ('The Witcher 3: Wild Hunt', 'Mundo Aberto'),
    ('Cyberpunk 2077', 'RPG'), ('Cyberpunk 2077', 'Mundo Aberto'),
    ('Red Dead Redemption 2', 'Aventura'), ('Red Dead Redemption 2', 'Mundo Aberto'),
    ('Grand Theft Auto V', 'Ação'), ('Grand Theft Auto V', 'Mundo Aberto'),
    ('Baldur''s Gate 3', 'RPG'), ('Baldur''s Gate 3', 'Estratégia'),
    ('Portal 2', 'Puzzle'), ('Portal 2', 'Aventura'),
    ('Half-Life 2', 'Shooter'), ('Half-Life 2', 'Aventura'),
    ('Counter-Strike 2', 'Shooter'), ('God of War', 'Ação'), ('God of War', 'Aventura'),
    ('Marvel''s Spider-Man Remastered', 'Ação'), ('Marvel''s Spider-Man Remastered', 'Mundo Aberto'),
    ('Resident Evil 4', 'Terror'), ('Resident Evil 4', 'Ação'),
    ('Dark Souls III', 'RPG'), ('Dark Souls III', 'Ação'),
    ('Sekiro: Shadows Die Twice', 'Ação'), ('Sekiro: Shadows Die Twice', 'Aventura'),
    ('DOOM Eternal', 'Shooter'), ('DOOM Eternal', 'Ação'),
    ('Final Fantasy VII Remake Intergrade', 'RPG'), ('Persona 5 Royal', 'RPG'),
    ('Super Mario Odyssey', 'Plataforma'), ('Super Mario Odyssey', 'Aventura'),
    ('Among Us', 'Indie'), ('Among Us', 'Estratégia')
) AS v(titulo, categoria)
JOIN jogo j ON j.titulo = v.titulo
JOIN categoria c ON c.nome_categoria = v.categoria
ON CONFLICT DO NOTHING;

INSERT INTO jogo_desenvolvedora (id_jogo, id_desenvolvedora)
SELECT j.id_jogo, d.id_desenvolvedora
FROM (VALUES
    ('Elden Ring', 'FromSoftware'), ('Hades', 'Supergiant Games'),
    ('Stardew Valley', 'ConcernedApe'), ('Celeste', 'Maddy Makes Games'),
    ('Terraria', 'Re-Logic'), ('Minecraft', 'Mojang Studios'),
    ('The Witcher 3: Wild Hunt', 'CD Projekt Red'),
    ('Cyberpunk 2077', 'CD Projekt Red'), ('Red Dead Redemption 2', 'Rockstar Studios'),
    ('Grand Theft Auto V', 'Rockstar North'), ('Baldur''s Gate 3', 'Larian Studios'),
    ('Portal 2', 'Valve'), ('Half-Life 2', 'Valve'), ('Counter-Strike 2', 'Valve'),
    ('God of War', 'Santa Monica Studio'), ('Marvel''s Spider-Man Remastered', 'Insomniac Games'),
    ('Resident Evil 4', 'Capcom'), ('Dark Souls III', 'FromSoftware'),
    ('Sekiro: Shadows Die Twice', 'FromSoftware'), ('DOOM Eternal', 'id Software'),
    ('Final Fantasy VII Remake Intergrade', 'Square Enix'),
    ('Persona 5 Royal', 'Atlus'), ('Super Mario Odyssey', 'Nintendo EPD'),
    ('Among Us', 'Innersloth')
) AS v(titulo, desenvolvedora)
JOIN jogo j ON j.titulo = v.titulo
JOIN desenvolvedora d ON d.nome = v.desenvolvedora
ON CONFLICT DO NOTHING;

INSERT INTO preco_regional (id_jogo, pais, moeda, preco)
SELECT j.id_jogo, 'BR', 'BRL', v.preco
FROM (VALUES
    ('Elden Ring', 299.90), ('Hades', 72.99), ('Stardew Valley', 24.99),
    ('Celeste', 36.99), ('Terraria', 32.99), ('Minecraft', 99.00),
    ('The Witcher 3: Wild Hunt', 129.99), ('Cyberpunk 2077', 199.90),
    ('Red Dead Redemption 2', 249.90), ('Grand Theft Auto V', 149.90),
    ('Baldur''s Gate 3', 199.99), ('Portal 2', 32.99), ('Half-Life 2', 32.99),
    ('Counter-Strike 2', 0.00), ('God of War', 199.90),
    ('Marvel''s Spider-Man Remastered', 249.90), ('Resident Evil 4', 249.90),
    ('Dark Souls III', 199.90), ('Sekiro: Shadows Die Twice', 199.90),
    ('DOOM Eternal', 149.90), ('Final Fantasy VII Remake Intergrade', 299.90),
    ('Persona 5 Royal', 299.90), ('Super Mario Odyssey', 299.00), ('Among Us', 14.99)
) AS v(titulo, preco)
JOIN jogo j ON j.titulo = v.titulo
ON CONFLICT (id_jogo, pais)
DO UPDATE SET moeda = EXCLUDED.moeda, preco = EXCLUDED.preco;
