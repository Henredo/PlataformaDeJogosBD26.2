SET client_encoding TO 'UTF8';
-- Exemplo opcional de DCL. Execute com um usuário autorizado a criar roles.
SET search_path TO public;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'catalogo_leitor') THEN
        CREATE ROLE catalogo_leitor NOLOGIN;
    END IF;
END;
$$;

GRANT CONNECT ON DATABASE plataforma_jogos TO catalogo_leitor;
GRANT USAGE ON SCHEMA public TO catalogo_leitor;
GRANT SELECT ON publicadora, franquia, desenvolvedora, categoria, jogo,
                jogo_categoria, jogo_desenvolvedora, preco_regional,
                vw_catalogo_jogos, vw_resumo_categorias, vw_precos_regionais,
                vw_jogos_sem_categoria, vw_jogos_por_desenvolvedora,
                mv_estatisticas_catalogo, mv_jogos_por_categoria
TO catalogo_leitor;

-- Para permitir login, um administrador pode conceder a role a um usuário local:
-- GRANT catalogo_leitor TO nome_do_usuario;
