SET client_encoding TO 'UTF8';

-- Reverte texto UTF-8 que foi interpretado como LATIN1 pelo cliente SQL.
DO $$
BEGIN
    UPDATE public.categoria
    SET nome_categoria = CASE
            WHEN POSITION(CHR(195) IN nome_categoria) > 0
                THEN CONVERT_FROM(CONVERT_TO(nome_categoria, 'LATIN1'), 'UTF8')
            ELSE nome_categoria END,
        descricao = CASE
            WHEN POSITION(CHR(195) IN descricao) > 0
                THEN CONVERT_FROM(CONVERT_TO(descricao, 'LATIN1'), 'UTF8')
            ELSE descricao END
    WHERE POSITION(CHR(195) IN nome_categoria) > 0
       OR POSITION(CHR(195) IN descricao) > 0;

    UPDATE public.publicadora
    SET nome = CASE
            WHEN POSITION(CHR(195) IN nome) > 0
                THEN CONVERT_FROM(CONVERT_TO(nome, 'LATIN1'), 'UTF8')
            ELSE nome END,
        pais = CASE
            WHEN POSITION(CHR(195) IN pais) > 0
                THEN CONVERT_FROM(CONVERT_TO(pais, 'LATIN1'), 'UTF8')
            ELSE pais END,
        site = CASE
            WHEN POSITION(CHR(195) IN site) > 0
                THEN CONVERT_FROM(CONVERT_TO(site, 'LATIN1'), 'UTF8')
            ELSE site END
    WHERE POSITION(CHR(195) IN nome) > 0
       OR POSITION(CHR(195) IN pais) > 0
       OR POSITION(CHR(195) IN site) > 0;

    UPDATE public.franquia
    SET nome = CONVERT_FROM(CONVERT_TO(nome, 'LATIN1'), 'UTF8')
    WHERE POSITION(CHR(195) IN nome) > 0;

    UPDATE public.desenvolvedora
    SET nome = CASE
            WHEN POSITION(CHR(195) IN nome) > 0
                THEN CONVERT_FROM(CONVERT_TO(nome, 'LATIN1'), 'UTF8')
            ELSE nome END,
        pais = CASE
            WHEN POSITION(CHR(195) IN pais) > 0
                THEN CONVERT_FROM(CONVERT_TO(pais, 'LATIN1'), 'UTF8')
            ELSE pais END,
        site = CASE
            WHEN POSITION(CHR(195) IN site) > 0
                THEN CONVERT_FROM(CONVERT_TO(site, 'LATIN1'), 'UTF8')
            ELSE site END
    WHERE POSITION(CHR(195) IN nome) > 0
       OR POSITION(CHR(195) IN pais) > 0
       OR POSITION(CHR(195) IN site) > 0;

    UPDATE public.jogo
    SET titulo = CASE
            WHEN POSITION(CHR(195) IN titulo) > 0
                THEN CONVERT_FROM(CONVERT_TO(titulo, 'LATIN1'), 'UTF8')
            ELSE titulo END,
        descricao = CASE
            WHEN POSITION(CHR(195) IN descricao) > 0
                THEN CONVERT_FROM(CONVERT_TO(descricao, 'LATIN1'), 'UTF8')
            ELSE descricao END,
        classificacao = CASE
            WHEN POSITION(CHR(195) IN classificacao) > 0
                THEN CONVERT_FROM(CONVERT_TO(classificacao, 'LATIN1'), 'UTF8')
            ELSE classificacao END
    WHERE POSITION(CHR(195) IN titulo) > 0
       OR POSITION(CHR(195) IN descricao) > 0
       OR POSITION(CHR(195) IN classificacao) > 0;

    UPDATE public.auditoria_jogos
    SET titulo = CONVERT_FROM(CONVERT_TO(titulo, 'LATIN1'), 'UTF8')
    WHERE POSITION(CHR(195) IN titulo) > 0;
END;
$$;
