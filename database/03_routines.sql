SET client_encoding TO 'UTF8';
SET search_path TO public;

CREATE OR REPLACE FUNCTION fn_contar_jogos_publicadora(p_id_publicadora INTEGER)
RETURNS BIGINT
LANGUAGE SQL
STABLE
AS $$
    SELECT COUNT(*) FROM jogo WHERE id_publicadora = p_id_publicadora;
$$;

CREATE OR REPLACE FUNCTION fn_listar_jogos(
    p_termo TEXT DEFAULT NULL,
    p_id_categoria INTEGER DEFAULT NULL
)
RETURNS TABLE (
    id_jogo INTEGER,
    titulo VARCHAR(150),
    preco NUMERIC(10, 2),
    data_lancamento DATE,
    classificacao VARCHAR(10),
    publicadora VARCHAR(100)
)
LANGUAGE SQL
STABLE
AS $$
    SELECT j.id_jogo, j.titulo, j.preco, j.data_lancamento, j.classificacao, p.nome
    FROM jogo j
    JOIN publicadora p ON p.id_publicadora = j.id_publicadora
    WHERE (p_termo IS NULL OR j.titulo ILIKE '%' || p_termo || '%')
      AND (p_id_categoria IS NULL OR EXISTS (
          SELECT 1 FROM jogo_categoria jc
          WHERE jc.id_jogo = j.id_jogo AND jc.id_categoria = p_id_categoria
      ))
    ORDER BY j.titulo;
$$;

CREATE OR REPLACE PROCEDURE pr_atualizar_preco_regional(
    p_id_jogo INTEGER,
    p_pais CHAR(2),
    p_moeda VARCHAR(3),
    p_preco NUMERIC(10, 2)
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO preco_regional (id_jogo, pais, moeda, preco)
    VALUES (p_id_jogo, UPPER(BTRIM(p_pais)), UPPER(BTRIM(p_moeda)), p_preco)
    ON CONFLICT (id_jogo, pais)
    DO UPDATE SET moeda = EXCLUDED.moeda, preco = EXCLUDED.preco;
END;
$$;

CREATE OR REPLACE FUNCTION fn_normalizar_jogo()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.titulo := BTRIM(NEW.titulo);
    IF NEW.titulo = '' THEN
        RAISE EXCEPTION 'O título do jogo não pode ficar vazio.' USING ERRCODE = '23514';
    END IF;
    IF NEW.classificacao IS NOT NULL THEN
        NEW.classificacao := BTRIM(NEW.classificacao);
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_normalizar_jogo ON jogo;
CREATE TRIGGER trg_normalizar_jogo
BEFORE INSERT OR UPDATE OF titulo, classificacao ON jogo
FOR EACH ROW EXECUTE FUNCTION fn_normalizar_jogo();

CREATE OR REPLACE FUNCTION fn_auditar_exclusao_jogo()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO auditoria_jogos (id_jogo, titulo, operacao)
    VALUES (OLD.id_jogo, OLD.titulo, 'DELETE');
    RETURN OLD;
END;
$$;

DROP TRIGGER IF EXISTS trg_auditar_exclusao_jogo ON jogo;
CREATE TRIGGER trg_auditar_exclusao_jogo
AFTER DELETE ON jogo
FOR EACH ROW EXECUTE FUNCTION fn_auditar_exclusao_jogo();

