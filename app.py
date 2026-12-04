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


class ServidorCatalogo(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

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
                consulta = """
                    SELECT * FROM vw_catalogo_jogos
                    WHERE (? = '' OR titulo ILIKE ?)
                      AND (? = 0 OR EXISTS (
                          SELECT 1 FROM jogo_categoria jc
                          WHERE jc.id_jogo = vw_catalogo_jogos.id_jogo
                            AND jc.id_categoria = ?
                      ))
                    ORDER BY titulo
                """
                categoria_id = inteiro_positivo(categoria, "Categoria") if categoria else 0
                self.responder_json(200, executar(
                    consulta, (termo, f"%{termo}%", categoria_id, categoria_id), True
                ))
                return

            listas = {
                "/api/categories": "SELECT id_categoria, nome_categoria FROM categoria ORDER BY nome_categoria",
                "/api/publishers": "SELECT id_publicadora, nome FROM publicadora ORDER BY nome",
                "/api/developers": "SELECT id_desenvolvedora, nome FROM desenvolvedora ORDER BY nome",
                "/api/franchises": "SELECT id_franquia, nome FROM franquia ORDER BY nome",
            }
            if metodo == "GET" and rota in listas:
                self.responder_json(200, executar(listas[rota], retornar=True))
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


def iniciar_servidor(porta: int = 8000):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), ServidorCatalogo)
    logging.info("Interface disponível em http://127.0.0.1:%s", porta)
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
    argumentos = parser.parse_args()
    iniciar_servidor(argumentos.port)
