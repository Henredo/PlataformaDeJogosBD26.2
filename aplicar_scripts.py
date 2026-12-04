"""Aplica os scripts SQL do banco da Plataforma de Jogos via ODBC.

Uso (a partir da raiz do projeto):
    python database/aplicar_scripts.py                    # 01, 02, 03, 04 e 07
    python database/aplicar_scripts.py --criar-banco      # cria o banco se não existir
    python database/aplicar_scripts.py --com-populares    # inclui o 08 (24 jogos de exemplo)
    python database/aplicar_scripts.py --com-acessos      # inclui o 06 (precisa permissão de CREATE ROLE)

Os scripts são idempotentes: podem ser executados mais de uma vez.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

PASTA_SQL = Path(__file__).resolve().parent
RAIZ = PASTA_SQL.parent
load_dotenv(RAIZ / ".env")

SCRIPTS_BASE = [
    ("01_schema.sql", "Tabelas, restrições e índices"),
    ("02_seed.sql", "Carga inicial de dados"),
    ("03_routines.sql", "Funções, procedures e gatilhos"),
    ("04_views.sql", "Views e views materializadas"),
    ("07_corrigir_codificacao.sql", "Correção de codificação de texto"),
]
SCRIPT_POPULARES = ("08_jogos_populares_24.sql", "24 jogos populares de exemplo")
SCRIPT_ACESSOS = ("06_acessos.sql", "Role de leitura (DCL)")

VIEWS = [
    "vw_catalogo_jogos", "vw_resumo_categorias", "vw_precos_regionais",
    "vw_jogos_sem_categoria", "vw_jogos_por_desenvolvedora",
    "mv_estatisticas_catalogo", "mv_jogos_por_categoria",
]


def string_conexao(banco: str) -> str:
    driver = os.getenv("DB_DRIVER", "PostgreSQL Unicode(x64)")
    return (
        f"DRIVER={{{driver}}};"
        f"SERVER={os.getenv('DB_SERVER', 'localhost')};"
        f"PORT={os.getenv('DB_PORT', '5432')};"
        f"DATABASE={banco};"
        f"UID={os.getenv('DB_USER', 'postgres')};"
        f"PWD={os.getenv('DB_PASSWORD', '')};"
    )


def criar_banco_se_necessario(nome: str) -> None:
    """Conecta ao banco administrativo 'postgres' e cria o banco do projeto."""
    conexao = pyodbc.connect(string_conexao("postgres"), autocommit=True, timeout=10)
    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = ?", (nome,))
        if cursor.fetchone():
            print(f"Banco '{nome}' já existe.")
        else:
            if not nome.replace("_", "").isalnum():
                raise ValueError("Nome de banco inválido em DB_DATABASE.")
            cursor.execute(f'CREATE DATABASE "{nome}"')
            print(f"Banco '{nome}' criado.")
    finally:
        conexao.close()


def aplicar(scripts: list[tuple[str, str]], banco: str) -> None:
    conexao = pyodbc.connect(string_conexao(banco), autocommit=False, timeout=10)
    try:
        cursor = conexao.cursor()
        for arquivo, descricao in scripts:
            caminho = PASTA_SQL / arquivo
            if not caminho.exists():
                raise FileNotFoundError(f"Script não encontrado: {caminho}")
            print(f"  -> {arquivo:<30} {descricao}")
            sql = caminho.read_text(encoding="utf-8")
            try:
                cursor.execute(sql)
                conexao.commit()
            except Exception:
                conexao.rollback()
                print(f"\nErro ao executar {arquivo}; alterações desse script foram desfeitas.")
                raise
        print("\nVerificação dos objetos criados:")
        for objeto in VIEWS:
            cursor.execute(f"SELECT COUNT(*) FROM {objeto}")
            print(f"  • {objeto:<32} {cursor.fetchone()[0]} registro(s)")
        cursor.execute("SELECT COUNT(*) FROM jogo")
        print(f"\nTotal de jogos no catálogo: {cursor.fetchone()[0]}")
    finally:
        conexao.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Aplica os scripts SQL da Plataforma de Jogos.")
    parser.add_argument("--criar-banco", action="store_true", help="cria o banco se ele não existir")
    parser.add_argument("--com-populares", action="store_true", help="inclui o script 08")
    parser.add_argument("--com-acessos", action="store_true", help="inclui o script 06")
    argumentos = parser.parse_args()

    banco = os.getenv("DB_DATABASE", "plataforma_jogos")
    servidor = f"{os.getenv('DB_SERVER', 'localhost')}:{os.getenv('DB_PORT', '5432')}"
    print("=" * 70)
    print(f"PostgreSQL | banco '{banco}' | servidor {servidor}")
    print("=" * 70)

    scripts = list(SCRIPTS_BASE)
    if argumentos.com_acessos:
        scripts.append(SCRIPT_ACESSOS)
    if argumentos.com_populares:
        scripts.append(SCRIPT_POPULARES)

    try:
        if argumentos.criar_banco:
            criar_banco_se_necessario(banco)
        print("\nAplicando scripts em ordem:")
        aplicar(scripts, banco)
    except (pyodbc.Error, OSError, ValueError) as erro:
        print(f"\nFalha: {erro}")
        return 1
    print("\nConcluído com sucesso.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
