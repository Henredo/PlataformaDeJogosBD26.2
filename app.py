"""API HTTP e interface web do catálogo de jogos."""
from __future__ import annotations

import json
import logging
import os
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import pyodbc
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "Interface"
MAX_BODY_SIZE = 1_000_000
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
load_dotenv(ROOT / ".env")


def conectar():
    driver = os.getenv("DB_DRIVER", "PostgreSQL Unicode(x64)")
    connection_string = (
        f"DRIVER={{{driver}}};"
        f"SERVER={os.getenv('DB_SERVER', 'localhost')};"
        f"PORT={os.getenv('DB_PORT', '5432')};"
        f"DATABASE={os.getenv('DB_DATABASE', 'plataforma_jogos')};"
        f"UID={os.getenv('DB_USER', 'postgres')};"
        f"PWD={os.getenv('DB_PASSWORD', '')};"
    )
    return pyodbc.connect(connection_string, autocommit=False, timeout=5)


def executar(sql: str, parametros: tuple = (), retornar: bool = False):
    conexao = conectar()
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, parametros)
        resultado = cursor.fetchall() if retornar else None
        if retornar:
            colunas = [coluna[0] for coluna in cursor.description]
            resultado = [dict(zip(colunas, linha)) for linha in resultado]
        conexao.commit()
        return resultado
    except Exception:
        conexao.rollback()
        raise
    finally:
        cursor.close()
        conexao.close()


def serializar(valor):
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, bytes):
        return valor.decode("utf-8")
    raise TypeError(f"Tipo não serializável: {type(valor).__name__}")


def inteiro_positivo(valor, campo: str) -> int:
    if isinstance(valor, bool):
        raise ValueError(f"{campo} deve ser um número inteiro.")
    try:
        numero = int(valor)
    except (TypeError, ValueError) as erro:
        raise ValueError(f"{campo} deve ser um número inteiro.") from erro
    if numero <= 0:
        raise ValueError(f"{campo} deve ser maior que zero.")
    return numero


def validar_jogo(dados: dict) -> tuple:
    titulo_informado = dados.get("titulo")
    if not isinstance(titulo_informado, str):
        raise ValueError("Informe um título com até 150 caracteres.")
    titulo = titulo_informado.strip()
    if not titulo or len(titulo) > 150:
        raise ValueError("Informe um título com até 150 caracteres.")
    try:
        preco = Decimal(str(dados.get("preco", "")))
    except InvalidOperation as erro:
        raise ValueError("Preço inválido.") from erro
    if (not preco.is_finite() or preco < 0 or preco > Decimal("99999999.99")
            or preco.as_tuple().exponent < -2):
        raise ValueError("O preço deve ser positivo e ter no máximo duas casas decimais.")
    lancamento = dados.get("data_lancamento")
    try:
        date.fromisoformat(str(lancamento))
    except (TypeError, ValueError) as erro:
        raise ValueError("Informe a data de lançamento no formato AAAA-MM-DD.") from erro
    publicadora = inteiro_positivo(dados.get("id_publicadora"), "Publicadora")
    franquia = dados.get("id_franquia")
    franquia = inteiro_positivo(franquia, "Franquia") if franquia not in (None, "") else None
    classificacao = str(dados.get("classificacao") or "").strip() or None
    if classificacao and len(classificacao) > 10:
        raise ValueError("A classificação deve ter até 10 caracteres.")
    descricao = str(dados.get("descricao") or "").strip() or None
    categorias = dados.get("categorias", [])
    desenvolvedoras = dados.get("desenvolvedoras", [])
    if not isinstance(categorias, list) or not isinstance(desenvolvedoras, list):
        raise ValueError("Categorias e desenvolvedoras devem ser listas de IDs.")
    categoria_ids = [inteiro_positivo(item, "Categoria") for item in categorias]
    desenvolvedora_ids = [
        inteiro_positivo(item, "Desenvolvedora") for item in desenvolvedoras
    ]
    return (
        titulo, preco, lancamento, descricao, classificacao, publicadora, franquia,
        list(dict.fromkeys(categoria_ids)), list(dict.fromkeys(desenvolvedora_ids)),
    )


def validar_texto_entidade(valor, campo: str, limite: int, obrigatorio: bool = False):
    if valor is None:
        if obrigatorio:
            raise ValueError(f"Informe {campo}.")
        return None
    if not isinstance(valor, str):
        raise ValueError(f"{campo.capitalize()} deve ser texto.")
    texto = valor.strip()
    if obrigatorio and not texto:
        raise ValueError(f"Informe {campo}.")
    if len(texto) > limite:
        raise ValueError(f"{campo.capitalize()} deve ter até {limite} caracteres.")
    return texto or None


def validar_entidade(tipo: str, dados: dict) -> tuple[str, tuple, str]:
    limites_nome = {
        "publishers": 100,
        "franchises": 150,
        "developers": 100,
        "categories": 40,
    }
    if tipo not in limites_nome:
        raise ValueError("Tipo de cadastro inválido.")
    nome = validar_texto_entidade(
        dados.get("nome"), "um nome", limites_nome[tipo], obrigatorio=True
    )
    if tipo == "publishers":
        pais = validar_texto_entidade(dados.get("pais"), "o país", 50)
        site = validar_texto_entidade(dados.get("site"), "o site", 150)
        return (
            "INSERT INTO publicadora (nome, pais, site) VALUES (?, ?, ?) RETURNING id_publicadora",
            (nome, pais, site),
            "Publicadora",
        )
    if tipo == "franchises":
        return (
            "INSERT INTO franquia (nome) VALUES (?) RETURNING id_franquia",
            (nome,),
            "Franquia",
        )
    if tipo == "developers":
        pais = validar_texto_entidade(dados.get("pais"), "o país", 50)
        site = validar_texto_entidade(dados.get("site"), "o site", 150)
        return (
            "INSERT INTO desenvolvedora (nome, pais, site) VALUES (?, ?, ?) RETURNING id_desenvolvedora",
            (nome, pais, site),
            "Desenvolvedora",
        )
    if tipo == "categories":
        descricao = validar_texto_entidade(dados.get("descricao"), "a descrição", 2000)
        return (
            "INSERT INTO categoria (nome_categoria, descricao) VALUES (?, ?) RETURNING id_categoria",
            (nome, descricao),
            "Categoria",
        )
    raise ValueError("Tipo de cadastro inválido.")


def validar_preco_regional(dados: dict, id_jogo=None) -> tuple[int, str, str, Decimal]:
    """Valida jogo, país (2 letras), moeda (3 letras) e preço de um preço regional."""
    id_jogo = inteiro_positivo(id_jogo if id_jogo is not None else dados.get("id_jogo"), "ID do jogo")
    pais = str(dados.get("pais", "")).strip().upper()
    moeda = str(dados.get("moeda", "")).strip().upper()
    try:
        preco = Decimal(str(dados.get("preco", "")))
    except InvalidOperation as erro:
        raise ValueError("Preço inválido.") from erro
    if len(pais) != 2 or not pais.isalpha():
        raise ValueError("O país deve usar um código de duas letras.")
    if len(moeda) != 3 or not moeda.isalpha():
        raise ValueError("A moeda deve usar um código de três letras.")
    if (not preco.is_finite() or preco < 0 or preco > Decimal("99999999.99")
            or preco.as_tuple().exponent < -2):
        raise ValueError("O preço deve ser não negativo e ter até duas casas decimais.")
    return id_jogo, pais, moeda, preco


ENTIDADES = {
    # tipo da rota: (tabela, coluna de ID, colunas editáveis na ordem do INSERT, rótulo)
    "publishers": ("publicadora", "id_publicadora", ("nome", "pais", "site"), "Publicadora"),
    "franchises": ("franquia", "id_franquia", ("nome",), "Franquia"),
    "developers": ("desenvolvedora", "id_desenvolvedora", ("nome", "pais", "site"), "Desenvolvedora"),
    "categories": ("categoria", "id_categoria", ("nome_categoria", "descricao"), "Categoria"),
}

CONSULTAS_LISTA_ENTIDADES = {
    "publishers": "SELECT id_publicadora, nome, pais, site FROM publicadora ORDER BY nome",
    "franchises": "SELECT id_franquia, nome FROM franquia ORDER BY nome",
    "developers": "SELECT id_desenvolvedora, nome, pais, site FROM desenvolvedora ORDER BY nome",
    "categories": "SELECT id_categoria, nome_categoria, descricao FROM categoria ORDER BY nome_categoria",
}


def consulta_atualizacao_entidade(tipo: str, id_entidade: int, dados: dict) -> tuple[str, tuple, str]:
    """Valida os dados e monta o UPDATE parametrizado de uma referência do catálogo."""
    _, valores, rotulo = validar_entidade(tipo, dados)
    tabela, coluna_id, colunas, _ = ENTIDADES[tipo]
    atribuicoes = ", ".join(f"{coluna} = ?" for coluna in colunas)
    return (
        f"UPDATE {tabela} SET {atribuicoes} WHERE {coluna_id} = ? RETURNING {coluna_id}",
        valores + (id_entidade,),
        rotulo,
    )


def consulta_exclusao_entidade(tipo: str, id_entidade: int) -> tuple[str, tuple, str]:
    """Monta o DELETE parametrizado de uma referência do catálogo."""
    if tipo not in ENTIDADES:
        raise ValueError("Tipo de cadastro inválido.")
    tabela, coluna_id, _, rotulo = ENTIDADES[tipo]
    return (
        f"DELETE FROM {tabela} WHERE {coluna_id} = ? RETURNING {coluna_id}",
        (id_entidade,),
        rotulo,
    )


def consulta_avancada(tipo: str, valor: str = "") -> tuple[str, tuple]:
    consultas = {
        "distinct-currencies": (
            "SELECT DISTINCT moeda FROM preco_regional ORDER BY moeda", (),
        ),
        "games-without-category": (
            """
            SELECT j.id_jogo, j.titulo
            FROM jogo j
            WHERE NOT EXISTS (
                SELECT 1 FROM jogo_categoria jc WHERE jc.id_jogo = j.id_jogo
            )
            ORDER BY j.titulo
            """, (),
        ),
        "above-average": (
            """
            SELECT id_jogo, titulo, preco
            FROM jogo
            WHERE preco > (SELECT AVG(preco) FROM jogo)
            ORDER BY preco DESC
            """, (),
        ),
        "join-inner": (
            """
            SELECT j.titulo, p.nome AS publicadora
            FROM jogo j INNER JOIN publicadora p USING (id_publicadora)
            ORDER BY j.titulo
            """, (),
        ),
        "join-left": (
            """
            SELECT j.titulo, f.nome AS franquia
            FROM jogo j LEFT JOIN franquia f USING (id_franquia)
            ORDER BY j.titulo
            """, (),
        ),
        "join-right": (
            """
            SELECT j.titulo, p.nome AS publicadora
            FROM jogo j RIGHT OUTER JOIN publicadora p USING (id_publicadora)
            ORDER BY p.nome, j.titulo
            """, (),
        ),
        "join-full": (
            """
            SELECT j.titulo, p.nome AS publicadora
            FROM jogo j FULL OUTER JOIN publicadora p USING (id_publicadora)
            ORDER BY p.nome, j.titulo
            """, (),
        ),
        "join-natural": (
            """
            SELECT titulo, nome_categoria
            FROM jogo NATURAL JOIN jogo_categoria
            JOIN categoria USING (id_categoria)
            ORDER BY titulo, nome_categoria
            """, (),
        ),
        "join-cross": (
            """
            SELECT p.nome AS publicadora, c.nome_categoria AS categoria
            FROM publicadora p CROSS JOIN categoria c
            ORDER BY p.nome, c.nome_categoria
            """, (),
        ),
        "set-union": (
            "SELECT nome FROM publicadora UNION SELECT nome FROM desenvolvedora ORDER BY nome", (),
        ),
        "set-union-all": (
            "SELECT nome FROM publicadora UNION ALL SELECT nome FROM desenvolvedora ORDER BY nome", (),
        ),
        "set-intersect": (
            "SELECT nome FROM publicadora INTERSECT SELECT nome FROM desenvolvedora ORDER BY nome", (),
        ),
        "set-except": (
            "SELECT nome FROM publicadora EXCEPT SELECT nome FROM desenvolvedora ORDER BY nome", (),
        ),
        "stats-categories": (
            """
            SELECT nome_categoria, quantidade_jogos, preco_medio
            FROM vw_resumo_categorias
            WHERE quantidade_jogos > 0
            ORDER BY quantidade_jogos DESC, nome_categoria
            """, (),
        ),
        "stats-currencies": (
            """
            SELECT moeda, COUNT(*) AS ofertas, ROUND(AVG(preco), 2) AS media,
                   MIN(preco) AS menor_preco, MAX(preco) AS maior_preco,
                   SUM(preco) AS soma_precos
            FROM preco_regional
            GROUP BY moeda
            HAVING COUNT(*) > 0
            ORDER BY moeda
            """, (),
        ),
        "stats-rollup": (
            """
            SELECT CASE WHEN GROUPING(moeda) = 1 THEN 'TODAS' ELSE moeda END AS moeda,
                   CASE WHEN GROUPING(pais) = 1 THEN 'TODOS' ELSE pais END AS pais,
                   COUNT(*) AS ofertas, SUM(preco) AS total_precos
            FROM preco_regional
            GROUP BY ROLLUP (moeda, pais)
            ORDER BY GROUPING(moeda), moeda, GROUPING(pais), pais
            """, (),
        ),
        "stats-cube": (
            """
            SELECT CASE WHEN GROUPING(moeda) = 1 THEN 'TODAS' ELSE moeda END AS moeda,
                   CASE WHEN GROUPING(pais) = 1 THEN 'TODOS' ELSE pais END AS pais,
                   COUNT(*) AS ofertas, SUM(preco) AS total_precos
            FROM preco_regional
            GROUP BY CUBE (moeda, pais)
            ORDER BY GROUPING(moeda), moeda, GROUPING(pais), pais
            """, (),
        ),
        "case-prices": (
            """
            SELECT titulo, preco,
                   CASE WHEN preco = 0 THEN 'Gratuito'
                        WHEN preco < 50 THEN 'Econômico'
                        WHEN preco < 150 THEN 'Intermediário'
                        ELSE 'Premium' END AS faixa_preco
            FROM jogo
            ORDER BY preco, titulo
            """, (),
        ),
        "cte-publishers": (
            """
            WITH resumo AS (
                SELECT id_publicadora, COUNT(*) AS quantidade_jogos,
                       ROUND(AVG(preco), 2) AS preco_medio
                FROM jogo
                GROUP BY id_publicadora
            )
            SELECT p.nome AS publicadora, COALESCE(r.quantidade_jogos, 0) AS quantidade_jogos,
                   COALESCE(r.preco_medio, 0) AS preco_medio
            FROM publicadora p LEFT JOIN resumo r USING (id_publicadora)
            ORDER BY quantidade_jogos DESC, p.nome
            """, (),
        ),
        "window-prices": (
            """
            SELECT j.titulo, pr.pais, pr.moeda, pr.preco,
                   ROUND(AVG(pr.preco) OVER (PARTITION BY pr.moeda), 2) AS media_moeda,
                   RANK() OVER (PARTITION BY pr.moeda ORDER BY pr.preco) AS ranking
            FROM preco_regional pr JOIN jogo j USING (id_jogo)
            ORDER BY pr.moeda, ranking, j.titulo
            """, (),
        ),
        "recursive-years": (
            """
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
            ORDER BY anos.ano
            """, (),
        ),
        "view-catalog": ("SELECT * FROM vw_catalogo_jogos ORDER BY titulo", ()),
        "view-regional": ("SELECT * FROM vw_precos_regionais ORDER BY titulo, pais", ()),
        "view-categories": ("SELECT * FROM vw_resumo_categorias ORDER BY quantidade_jogos DESC", ()),
        "materialized-catalog": ("SELECT * FROM mv_estatisticas_catalogo", ()),
        "materialized-categories": ("SELECT * FROM mv_jogos_por_categoria ORDER BY quantidade_jogos DESC", ()),
        "audit-log": (
            """
            SELECT id_jogo, titulo, operacao, realizado_em, usuario_banco
            FROM auditoria_jogos
            ORDER BY realizado_em DESC
            """, (),
        ),
        "metadata-indexes": (
            """
            SELECT tablename AS tabela, indexname AS indice, indexdef AS definicao
            FROM pg_indexes
            WHERE schemaname = 'public'
              AND tablename IN ('jogo', 'preco_regional', 'jogo_categoria', 'jogo_desenvolvedora')
            ORDER BY tablename, indexname
            """, (),
        ),
    }

    if tipo == "search":
        return (
            """
            SELECT id_jogo, titulo, preco, data_lancamento, publicadora
            FROM vw_catalogo_jogos
            WHERE titulo ILIKE ?
            ORDER BY titulo
            """, (f"%{valor.strip()}%",),
        )
    if tipo == "price-range":
        try:
            faixa = [Decimal(parte.strip()) for parte in valor.split(",")]
        except (InvalidOperation, ValueError) as erro:
            raise ValueError("Informe a faixa como preço mínimo,preço máximo (ex.: 10,100).") from erro
        if (len(faixa) != 2 or any(not item.is_finite() or item < 0 for item in faixa)
                or faixa[0] > faixa[1]):
            raise ValueError("A faixa de preço é inválida; informe mínimo e máximo não negativos.")
        return (
            "SELECT id_jogo, titulo, preco FROM jogo WHERE preco BETWEEN ? AND ? ORDER BY preco, titulo",
            tuple(faixa),
        )
    if tipo in {"games-with-regional-price", "some-regional", "all-regional"}:
        moeda = valor.strip().upper()
        if len(moeda) != 3 or not moeda.isalpha():
            raise ValueError("Informe uma moeda ISO de três letras, por exemplo BRL.")
        if tipo == "games-with-regional-price":
            return (
                """
                SELECT j.titulo, j.preco
                FROM jogo j
                WHERE EXISTS (
                    SELECT 1 FROM preco_regional pr
                    WHERE pr.id_jogo = j.id_jogo AND pr.moeda = ?
                )
                ORDER BY j.titulo
                """, (moeda,),
            )
        operador = "> SOME" if tipo == "some-regional" else ">= ALL"
        return (
            f"""
            SELECT titulo, preco
            FROM jogo
            WHERE preco {operador} (
                SELECT preco FROM preco_regional WHERE moeda = ?
            )
            ORDER BY preco DESC
            """, (moeda,),
        )
    if tipo == "function-search":
        return ("SELECT * FROM fn_listar_jogos(NULLIF(?, ''), NULL)", (valor.strip(),))
    if tipo == "function-publisher-count":
        publisher_id = inteiro_positivo(valor, "ID da publicadora")
        return ("SELECT fn_contar_jogos_publicadora(?) AS quantidade_jogos", (publisher_id,))
    if tipo not in consultas:
        raise ValueError("Tipo de consulta avançada inválido.")
    return consultas[tipo]


TABELAS_CONSULTA = {
    "jogo": "Jogos",
    "publicadora": "Publicadoras",
    "franquia": "Franquias",
    "desenvolvedora": "Desenvolvedoras",
    "categoria": "Categorias",
    "preco_regional": "Preços regionais",
    "jogo_categoria": "Relação jogo-categoria",
    "jogo_desenvolvedora": "Relação jogo-desenvolvedora",
    "auditoria_jogos": "Auditoria",
}

CHAVES_RELACIONAIS = {
    frozenset(("jogo", "publicadora")): (
        "jogo", "id_publicadora", "publicadora", "id_publicadora",
    ),
    frozenset(("jogo", "franquia")): (
        "jogo", "id_franquia", "franquia", "id_franquia",
    ),
    frozenset(("jogo", "preco_regional")): (
        "jogo", "id_jogo", "preco_regional", "id_jogo",
    ),
    frozenset(("jogo", "jogo_categoria")): (
        "jogo", "id_jogo", "jogo_categoria", "id_jogo",
    ),
    frozenset(("jogo", "jogo_desenvolvedora")): (
        "jogo", "id_jogo", "jogo_desenvolvedora", "id_jogo",
    ),
    frozenset(("categoria", "jogo_categoria")): (
        "jogo_categoria", "id_categoria", "categoria", "id_categoria",
    ),
    frozenset(("desenvolvedora", "jogo_desenvolvedora")): (
        "jogo_desenvolvedora", "id_desenvolvedora",
        "desenvolvedora", "id_desenvolvedora",
    ),
}

TIPOS_JUNCAO = {
    "inner": "INNER JOIN",
    "left": "LEFT JOIN",
    "right": "RIGHT JOIN",
    "full": "FULL OUTER JOIN",
    "cross": "CROSS JOIN",
}


def consulta_relacoes(
    relacao_a: str, relacao_b: str, tipo_juncao: str
) -> tuple[str, tuple]:
    if relacao_a not in TABELAS_CONSULTA or relacao_b not in TABELAS_CONSULTA:
        raise ValueError("Escolha relações disponíveis no catálogo.")
    if relacao_a == relacao_b:
        raise ValueError("Escolha duas relações diferentes.")
    if tipo_juncao not in TIPOS_JUNCAO:
        raise ValueError("Tipo de junção inválido.")

    juncao = TIPOS_JUNCAO[tipo_juncao]
    consulta = (
        "SELECT to_jsonb(a)::text AS relacao_a, to_jsonb(b)::text AS relacao_b "
        f"FROM {relacao_a} a {juncao} {relacao_b} b"
    )
    if tipo_juncao != "cross":
        chaves = CHAVES_RELACIONAIS.get(frozenset((relacao_a, relacao_b)))
        if chaves is None:
            raise ValueError(
                "Essas relações não possuem uma ligação direta. "
                "Escolha uma relação de associação ou use CROSS JOIN."
            )
        tabela_fk, coluna_fk, tabela_referida, coluna_referida = chaves
        coluna_a = coluna_fk if relacao_a == tabela_fk else coluna_referida
        coluna_b = coluna_fk if relacao_b == tabela_fk else coluna_referida
        consulta += f" ON a.{coluna_a} = b.{coluna_b}"
    return consulta, ()


def salvar_jogo_no_banco(id_jogo, dados):
    """Insere (id_jogo=None) ou atualiza um jogo e suas associações em uma única transação."""
    (titulo, preco, lancamento, descricao, classificacao, publicadora, franquia,
     categorias, desenvolvedoras) = dados
    conexao = conectar()
    cursor = conexao.cursor()
    try:
        if id_jogo is None:
            cursor.execute("""
                INSERT INTO jogo (titulo, preco, data_lancamento, descricao, classificacao,
                                  id_publicadora, id_franquia)
                VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id_jogo
            """, (titulo, preco, lancamento, descricao, classificacao, publicadora, franquia))
            id_salvo = cursor.fetchone()[0]
        else:
            cursor.execute("""
                UPDATE jogo SET titulo = ?, preco = ?, data_lancamento = ?, descricao = ?,
                                classificacao = ?, id_publicadora = ?, id_franquia = ?
                WHERE id_jogo = ? RETURNING id_jogo
            """, (titulo, preco, lancamento, descricao, classificacao, publicadora,
                  franquia, id_jogo))
            linha = cursor.fetchone()
            if linha is None:
                conexao.rollback()
                return None
            id_salvo = linha[0]
            cursor.execute("DELETE FROM jogo_categoria WHERE id_jogo = ?", (id_salvo,))
            cursor.execute("DELETE FROM jogo_desenvolvedora WHERE id_jogo = ?", (id_salvo,))
        if categorias:
            cursor.executemany(
                "INSERT INTO jogo_categoria (id_jogo, id_categoria) VALUES (?, ?)",
                [(id_salvo, item) for item in categorias],
            )
        if desenvolvedoras:
            cursor.executemany(
                "INSERT INTO jogo_desenvolvedora (id_jogo, id_desenvolvedora) VALUES (?, ?)",
                [(id_salvo, item) for item in desenvolvedoras],
            )
        conexao.commit()
        return id_salvo
    except Exception:
        conexao.rollback()
        raise
    finally:
        cursor.close()
        conexao.close()


class ServidorCatalogo(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

    def guess_type(self, path):
        content_type = super().guess_type(path)
        if content_type and content_type.startswith("text/") and "charset=" not in content_type:
            return f"{content_type}; charset=utf-8"
        return content_type

    def log_message(self, formato, *args):
        logging.info("%s - %s", self.address_string(), formato % args)

    def responder_json(self, status: int, dados):
        corpo = json.dumps(dados, ensure_ascii=False, default=serializar).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(corpo)

    def ler_json(self) -> dict:
        tamanho = int(self.headers.get("Content-Length", "0"))
        if tamanho <= 0 or tamanho > MAX_BODY_SIZE:
            raise ValueError("Corpo da requisição ausente ou acima do limite de 1 MB.")
        try:
            dados = json.loads(self.rfile.read(tamanho))
        except (json.JSONDecodeError, UnicodeDecodeError) as erro:
            raise ValueError("O corpo da requisição deve ser um JSON válido.") from erro
        if not isinstance(dados, dict):
            raise ValueError("O corpo JSON deve ser um objeto.")
        return dados

    def tratar_erro(self, erro):
        if isinstance(erro, (ValueError, KeyError)):
            self.responder_json(400, {"erro": str(erro)})
        elif isinstance(erro, pyodbc.IntegrityError):
            logging.warning("Restrição do banco recusou a operação: %s", erro)
            self.responder_json(409, {"erro": "A operação viola uma restrição do banco de dados."})
        elif isinstance(erro, pyodbc.Error):
            logging.exception("Falha ao acessar o banco de dados")
            self.responder_json(503, {"erro": "Não foi possível acessar o banco de dados."})
        else:
            logging.exception("Erro interno na API")
            self.responder_json(500, {"erro": "Erro interno ao processar a requisição."})

    def executar_api(self, metodo: str):
        url = urlparse(self.path)
        rota = unquote(url.path)
        partes = rota.strip("/").split("/")
        try:
            if metodo == "GET" and rota == "/api/status":
                executar("SELECT 1")
                self.responder_json(200, {"status": "ok", "banco": "conectado"})
                return

            if metodo == "GET" and rota == "/api/games":
                parametros = parse_qs(url.query)
                termo = parametros.get("busca", [""])[0].strip()
                categoria = parametros.get("categoria", [""])[0]
                ordenacao = parametros.get("ordem", ["title"])[0]
                ordenacoes = {
                    "title": "titulo",
                    "release_desc": "data_lancamento DESC, titulo",
                    "price_asc": "preco, titulo",
                    "price_desc": "preco DESC, titulo",
                }
                if ordenacao not in ordenacoes:
                    raise ValueError("Ordenação inválida.")
                consulta = """
                    SELECT * FROM vw_catalogo_jogos
                    WHERE (? = '' OR titulo ILIKE ?)
                      AND (? = 0 OR EXISTS (
                          SELECT 1 FROM jogo_categoria jc
                          WHERE jc.id_jogo = vw_catalogo_jogos.id_jogo
                            AND jc.id_categoria = ?
                      ))
                    ORDER BY {ordenacao}
                """
                categoria_id = inteiro_positivo(categoria, "Categoria") if categoria else 0
                self.responder_json(200, executar(
                    consulta.format(ordenacao=ordenacoes[ordenacao]),
                    (termo, f"%{termo}%", categoria_id, categoria_id), True
                ))
                return

            listas = {f"/api/{tipo}": sql for tipo, sql in CONSULTAS_LISTA_ENTIDADES.items()}
            if metodo == "GET" and rota in listas:
                self.responder_json(200, executar(listas[rota], retornar=True))
                return

            if metodo == "POST" and rota in {
                "/api/publishers", "/api/franchises", "/api/developers", "/api/categories"
            }:
                tipo = rota.rsplit("/", 1)[1]
                consulta, valores, entidade = validar_entidade(tipo, self.ler_json())
                id_coluna = {
                    "publishers": "id_publicadora",
                    "franchises": "id_franquia",
                    "developers": "id_desenvolvedora",
                    "categories": "id_categoria",
                }[tipo]
                resultado = executar(consulta, valores, retornar=True)
                self.responder_json(201, {
                    id_coluna: resultado[0][id_coluna],
                    "mensagem": f"{entidade} cadastrada.",
                })
                return

            if (metodo in {"PUT", "DELETE"} and len(partes) == 3
                    and partes[0] == "api" and partes[1] in ENTIDADES):
                tipo = partes[1]
                id_entidade = inteiro_positivo(partes[2], "ID do cadastro")
                if metodo == "PUT":
                    consulta, valores, rotulo = consulta_atualizacao_entidade(
                        tipo, id_entidade, self.ler_json()
                    )
                    try:
                        resultado = executar(consulta, valores, retornar=True)
                    except pyodbc.IntegrityError:
                        self.responder_json(409, {
                            "erro": "Já existe um cadastro com esse nome ou os dados violam uma restrição."
                        })
                        return
                    mensagem = f"{rotulo} atualizada."
                else:
                    consulta, valores, rotulo = consulta_exclusao_entidade(tipo, id_entidade)
                    try:
                        resultado = executar(consulta, valores, retornar=True)
                    except pyodbc.IntegrityError:
                        self.responder_json(409, {
                            "erro": "Não é possível excluir: ainda há jogos vinculados a este cadastro."
                        })
                        return
                    mensagem = f"{rotulo} excluída."
                if not resultado:
                    self.responder_json(404, {"erro": f"{rotulo} não encontrada."})
                else:
                    self.responder_json(200, {"mensagem": mensagem})
                return

            if metodo == "GET" and rota == "/api/metrics":
                resultado = executar("""
                    SELECT COUNT(*) AS total_jogos,
                           COALESCE(ROUND(AVG(preco), 2), 0) AS preco_medio,
                           COUNT(DISTINCT id_publicadora) AS total_publicadoras
                    FROM jogo
                """, retornar=True)
                self.responder_json(200, resultado[0])
                return

            if metodo == "GET" and rota == "/api/advanced/query":
                parametros = parse_qs(url.query)
                tipo = parametros.get("tipo", [""])[0]
                valor = parametros.get("valor", [""])[0]
                if tipo == "custom-relations":
                    consulta, valores = consulta_relacoes(
                        parametros.get("relacao_a", [""])[0],
                        parametros.get("relacao_b", [""])[0],
                        parametros.get("juncao", [""])[0],
                    )
                else:
                    consulta, valores = consulta_avancada(tipo, valor)
                resultado = executar(f"{consulta}\nLIMIT 500", valores, True)
                colunas = list(resultado[0].keys()) if resultado else []
                self.responder_json(200, {"colunas": colunas, "linhas": resultado})
                return

            if metodo == "POST" and rota == "/api/advanced/refresh":
                executar("CALL pr_atualizar_relatorios()")
                self.responder_json(200, {"mensagem": "Relatórios materializados atualizados."})
                return

            if metodo == "POST" and rota == "/api/advanced/regional-price":
                id_jogo, pais, moeda, preco = validar_preco_regional(self.ler_json())
                try:
                    executar(
                        "CALL pr_atualizar_preco_regional(?, ?, ?, ?)",
                        (id_jogo, pais, moeda, preco),
                    )
                except pyodbc.IntegrityError:
                    self.responder_json(404, {"erro": "Jogo não encontrado."})
                    return
                self.responder_json(200, {"mensagem": "Preço regional atualizado."})
                return

            if (len(partes) >= 4 and partes[:2] == ["api", "games"]
                    and partes[3] == "regional-prices"):
                id_jogo = inteiro_positivo(partes[2], "ID do jogo")
                if metodo == "GET" and len(partes) == 4:
                    if not executar("SELECT 1 FROM jogo WHERE id_jogo = ?", (id_jogo,), True):
                        self.responder_json(404, {"erro": "Jogo não encontrado."})
                        return
                    self.responder_json(200, executar(
                        "SELECT pais, moeda, preco FROM preco_regional "
                        "WHERE id_jogo = ? ORDER BY pais", (id_jogo,), True,
                    ))
                    return
                if metodo == "DELETE" and len(partes) == 5:
                    pais = partes[4].strip().upper()
                    if len(pais) != 2 or not pais.isalpha():
                        raise ValueError("O país deve usar um código de duas letras.")
                    apagado = executar(
                        "DELETE FROM preco_regional WHERE id_jogo = ? AND pais = ? RETURNING pais",
                        (id_jogo, pais), True,
                    )
                    if not apagado:
                        self.responder_json(404, {"erro": "Preço regional não encontrado."})
                    else:
                        self.responder_json(200, {"mensagem": "Preço regional excluído."})
                    return


            if metodo == "GET" and len(partes) == 3 and partes[:2] == ["api", "games"]:
                id_jogo = inteiro_positivo(partes[2], "ID do jogo")
                resultado = executar("""
                    SELECT j.id_jogo, j.titulo, j.preco, j.data_lancamento, j.descricao,
                           j.classificacao, j.id_publicadora, j.id_franquia,
                           COALESCE((SELECT JSON_AGG(id_categoria)::text FROM jogo_categoria
                                     WHERE id_jogo = j.id_jogo), '[]') AS categorias,
                           COALESCE((SELECT JSON_AGG(id_desenvolvedora)::text FROM jogo_desenvolvedora
                                     WHERE id_jogo = j.id_jogo), '[]') AS desenvolvedoras
                    FROM jogo j WHERE j.id_jogo = ?
                """, (id_jogo,), True)
                if not resultado:
                    self.responder_json(404, {"erro": "Jogo não encontrado."})
                    return
                for chave in ("categorias", "desenvolvedoras"):
                    resultado[0][chave] = json.loads(resultado[0][chave])
                self.responder_json(200, resultado[0])
                return

            if metodo == "POST" and rota == "/api/games":
                dados = validar_jogo(self.ler_json())
                id_jogo = self.salvar_jogo(None, dados)
                self.responder_json(201, {"id_jogo": id_jogo, "mensagem": "Jogo cadastrado."})
                return

            if metodo == "PUT" and len(partes) == 3 and partes[:2] == ["api", "games"]:
                id_jogo = inteiro_positivo(partes[2], "ID do jogo")
                dados = validar_jogo(self.ler_json())
                salvo = self.salvar_jogo(id_jogo, dados)
                if salvo is None:
                    self.responder_json(404, {"erro": "Jogo não encontrado."})
                else:
                    self.responder_json(200, {"id_jogo": id_jogo, "mensagem": "Jogo atualizado."})
                return

            if metodo == "DELETE" and len(partes) == 3 and partes[:2] == ["api", "games"]:
                id_jogo = inteiro_positivo(partes[2], "ID do jogo")
                apagado = executar("DELETE FROM jogo WHERE id_jogo = ? RETURNING id_jogo",
                                   (id_jogo,), True)
                if not apagado:
                    self.responder_json(404, {"erro": "Jogo não encontrado."})
                else:
                    self.responder_json(200, {"mensagem": "Jogo removido."})
                return

            self.responder_json(404, {"erro": "Rota não encontrada."})
        except Exception as erro:
            self.tratar_erro(erro)

    def salvar_jogo(self, id_jogo, dados):
        return salvar_jogo_no_banco(id_jogo, dados)

    def do_GET(self):
        if self.path.startswith("/api/"):
            self.executar_api("GET")
        else:
            super().do_GET()

    def do_POST(self):
        self.executar_api("POST")

    def do_PUT(self):
        self.executar_api("PUT")

    def do_DELETE(self):
        self.executar_api("DELETE")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Allow", "GET, POST, PUT, DELETE, OPTIONS")
        self.end_headers()


def iniciar_servidor(porta: int = 8000, host: str | None = None):
    host = host or os.getenv("APP_HOST", "127.0.0.1")
    servidor = ThreadingHTTPServer((host, porta), ServidorCatalogo)
    logging.info("Interface disponível em http://%s:%s", host, porta)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        logging.info("Encerrando servidor.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Catálogo digital de jogos")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    parser.add_argument("--host", default=os.getenv("APP_HOST", "127.0.0.1"))
    argumentos = parser.parse_args()
    iniciar_servidor(argumentos.port, argumentos.host)
