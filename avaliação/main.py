"""
Pré-requisitos:
  1. Banco criado e povoado conforme PlataformaOFC.md:
       CREATE DATABASE plataforma_jogos;
       -- executar o esquema e os INSERTs do documento nesse banco
  2. Driver ODBC do PostgreSQL instalado.
  3. Instalar pyodbc: python -m pip install pyodbc
"""

import os
import getpass
from decimal import Decimal, InvalidOperation
from datetime import date

import pyodbc


def conectar():
    driver = os.getenv("PGODBC_DRIVER", "PostgreSQL Unicode")
    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "5432")
    database = os.getenv("PGDATABASE", "plataforma_jogos")
    usuario = os.getenv("PGUSER", "postgres")
    senha = os.getenv("PGPASSWORD") or getpass.getpass(
        f"Senha do usuário PostgreSQL '{usuario}': "
    )

    string_conexao = (
        f"DRIVER={{{driver}}};"
        f"SERVER={host};"
        f"PORT={port};"
        f"DATABASE={database};"
        f"UID={usuario};"
        f"PWD={senha};"
    )
    return pyodbc.connect(string_conexao)


def ler_texto(prompt, permitir_vazio=False):
    while True:
        valor = input(prompt).strip()
        if valor or permitir_vazio:
            return valor
        print("Este campo é obrigatório.")


def ler_int(prompt, permitir_nulo=False):
    while True:
        valor = input(prompt).strip()
        if permitir_nulo and not valor:
            return None
        try:
            return int(valor)
        except ValueError:
            print("Digite um número inteiro válido.")


def ler_decimal(prompt):
    while True:
        valor = input(prompt).strip().replace(",", ".")
        try:
            numero = Decimal(valor)
            if numero < 0:
                print("O preço não pode ser negativo.")
                continue
            return numero
        except (InvalidOperation, ValueError):
            print("Digite um preço válido, por exemplo 49.90.")


def executar(cursor, conexao, sql, parametros=(), mostrar=True, commit=False):
    """Executa SQL parametrizado e imprime o conjunto de resultados, se houver."""
    try:
        cursor.execute(sql, parametros)
        if commit:
            conexao.commit()
            print("Operação concluída.")
            return
        if cursor.description:
            colunas = [coluna[0] for coluna in cursor.description]
            linhas = cursor.fetchall()
            if not linhas:
                print("A consulta não retornou registros.")
                return
            print(" | ".join(colunas))
            print("-" * 80)
            for linha in linhas:
                print(" | ".join(str(valor) if valor is not None else "NULL"
                                for valor in linha))
        elif mostrar:
            print("Comando executado.")
    except pyodbc.Error as erro:
        conexao.rollback()
        print(f"Erro no banco de dados: {erro}")


def proximo_id(cursor, tabela, coluna_id):
    # Os nomes de tabela/coluna vêm exclusivamente das chamadas internas.
    cursor.execute(f"SELECT COALESCE(MAX({coluna_id}), 0) + 1 FROM {tabela}")
    return cursor.fetchone()[0]


# ---------------------------------------------------------------------------
# CADASTROS (DML)
# ---------------------------------------------------------------------------

def inserir_franquia(cursor, conexao):
    nome = ler_texto("Nome da franquia: ")
    novo_id = proximo_id(cursor, "franquia", "id_franquia")
    executar(cursor, conexao,
             "INSERT INTO franquia (id_franquia, nome) VALUES (?, ?)",
             (novo_id, nome), commit=True)


def inserir_publicadora(cursor, conexao):
    nome = ler_texto("Nome da publicadora: ")
    pais = ler_texto("País (deixe vazio se desconhecido): ", True) or None
    site = ler_texto("Site (opcional): ", True) or None
    novo_id = proximo_id(cursor, "publicadora", "id_publicadora")
    executar(cursor, conexao,
             """INSERT INTO publicadora (id_publicadora, nome, pais, site)
                VALUES (?, ?, ?, ?)""",
             (novo_id, nome, pais, site), commit=True)


def inserir_jogo(cursor, conexao):
    titulo = ler_texto("Título do jogo: ")
    preco = ler_decimal("Preço base: ")
    data_texto = ler_texto("Data de lançamento (AAAA-MM-DD): ")
    try:
        data_lancamento = date.fromisoformat(data_texto)
    except ValueError:
        print("Data inválida. Use o formato AAAA-MM-DD.")
        return
    descricao = ler_texto("Descrição (opcional): ", True) or None
    classificacao = ler_texto("Classificação indicativa (opcional): ", True) or None
    id_publicadora = ler_int("ID da publicadora: ")
    id_franquia = ler_int("ID da franquia (Enter se não houver): ", True)
    novo_id = proximo_id(cursor, "jogo", "id_jogo")
    executar(cursor, conexao, """
        INSERT INTO jogo
            (id_jogo, titulo, preco, data_lancamento, descricao,
             classificacao, id_publicadora, id_franquia)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (novo_id, titulo, preco, data_lancamento, descricao,
          classificacao, id_publicadora, id_franquia), commit=True)


def inserir_categoria(cursor, conexao):
    nome = ler_texto("Nome da categoria: ")
    descricao = ler_texto("Descrição (opcional): ", True) or None
    novo_id = proximo_id(cursor, "categoria", "id_categoria")
    executar(cursor, conexao, """
        INSERT INTO categoria (id_categoria, nome_categoria, descricao)
        VALUES (?, ?, ?)
    """, (novo_id, nome, descricao), commit=True)


def inserir_desenvolvedora(cursor, conexao):
    nome = ler_texto("Nome da desenvolvedora: ")
    pais = ler_texto("País (opcional): ", True) or None
    site = ler_texto("Site (opcional): ", True) or None
    novo_id = proximo_id(cursor, "desenvolvedora", "id_desenvolvedora")
    executar(cursor, conexao, """
        INSERT INTO desenvolvedora (id_desenvolvedora, nome, pais, site)
        VALUES (?, ?, ?, ?)
    """, (novo_id, nome, pais, site), commit=True)


def inserir_preco_regional(cursor, conexao):
    id_jogo = ler_int("ID do jogo: ")
    pais = ler_texto("Código do país com 2 letras (ex.: BR): ").upper()
    if len(pais) != 2:
        print("O código do país deve ter exatamente 2 caracteres.")
        return
    moeda = ler_texto("Moeda com 3 letras (ex.: BRL): ").upper()
    if len(moeda) != 3:
        print("O código da moeda deve ter exatamente 3 caracteres.")
        return
    preco = ler_decimal("Preço regional: ")
    executar(cursor, conexao, """
        INSERT INTO preco_regional (id_jogo, pais, moeda, preco)
        VALUES (?, ?, ?, ?)
    """, (id_jogo, pais, moeda, preco), commit=True)


def inserir_jogo_categoria(cursor, conexao):
    id_jogo = ler_int("ID do jogo: ")
    id_categoria = ler_int("ID da categoria: ")
    executar(cursor, conexao, """
        INSERT INTO jogo_categoria (id_jogo, id_categoria)
        VALUES (?, ?)
    """, (id_jogo, id_categoria), commit=True)


def inserir_jogo_desenvolvedora(cursor, conexao):
    id_jogo = ler_int("ID do jogo: ")
    id_desenvolvedora = ler_int("ID da desenvolvedora: ")
    executar(cursor, conexao, """
        INSERT INTO jogo_desenvolvedora (id_jogo, id_desenvolvedora)
        VALUES (?, ?)
    """, (id_jogo, id_desenvolvedora), commit=True)


# ---------------------------------------------------------------------------
# CONSULTAS: cada opção demonstra uma construção SQL diferente do documento.
# ---------------------------------------------------------------------------

CONSULTAS = {
    "1": ("SELECT ALL — todos os jogos", """
        SELECT ALL * FROM jogo ORDER BY id_jogo
    """, ()),
    "2": ("INNER JOIN — jogos e publicadoras", """
        SELECT j.titulo, p.nome AS publicadora
        FROM jogo AS j
        INNER JOIN publicadora AS p
            ON j.id_publicadora = p.id_publicadora
        ORDER BY j.titulo
    """, ()),
    "3": ("RIGHT OUTER JOIN — todas as publicadoras, mesmo sem jogo", """
        SELECT j.titulo, p.nome AS publicadora
        FROM jogo AS j
        RIGHT OUTER JOIN publicadora AS p
            ON j.id_publicadora = p.id_publicadora
        ORDER BY p.nome, j.titulo
    """, ()),
    "4": ("LEFT OUTER JOIN — jogos e franquias opcionais", """
        SELECT j.titulo, f.nome AS franquia
        FROM jogo AS j
        LEFT OUTER JOIN franquia AS f
            ON j.id_franquia = f.id_franquia
        ORDER BY j.titulo
    """, ()),
    "5": ("FULL OUTER JOIN — jogos e franquias", """
        SELECT j.titulo, f.nome AS franquia
        FROM jogo AS j
        FULL OUTER JOIN franquia AS f
            ON j.id_franquia = f.id_franquia
        ORDER BY j.titulo NULLS LAST, f.nome NULLS LAST
    """, ()),
    "6": ("NATURAL JOIN — jogos com franquia correspondente", """
        SELECT titulo, nome
        FROM jogo NATURAL JOIN franquia
        ORDER BY titulo
    """, ()),
    "7": ("INTERSECT — lançados desde 2010 e com preço abaixo de 100", """
        SELECT titulo FROM jogo WHERE data_lancamento >= DATE '2010-01-01'
        INTERSECT
        SELECT titulo FROM jogo WHERE preco < 100
        ORDER BY titulo
    """, ()),
    "8": ("UNION — nomes sem duplicação entre publicadoras/desenvolvedoras", """
        SELECT nome FROM publicadora
        UNION
        SELECT nome FROM desenvolvedora
        ORDER BY nome
    """, ()),
    "9": ("UNION ALL — nomes preservando duplicatas", """
        SELECT nome FROM publicadora
        UNION ALL
        SELECT nome FROM desenvolvedora
    """, ()),
    "10": ("EXCEPT — publicadoras que não aparecem como desenvolvedora", """
        SELECT nome FROM publicadora
        EXCEPT
        SELECT nome FROM desenvolvedora
        ORDER BY nome
    """, ()),
    "11": ("DISTINCT — países com preço regional", """
        SELECT DISTINCT pais AS codigo_pais
        FROM preco_regional
        ORDER BY pais
    """, ()),
    "12": ("LIKE — buscar título por trecho", None, "like"),
    "13": ("BETWEEN — jogos dentro de uma faixa de preço", None, "between"),
    "14": ("IS NULL — jogos sem franquia", """
        SELECT titulo FROM jogo WHERE id_franquia IS NULL ORDER BY titulo
    """, ()),
    "15": ("IS NOT NULL — jogos associados a uma franquia", """
        SELECT titulo FROM jogo WHERE id_franquia IS NOT NULL ORDER BY titulo
    """, ()),
    "16": ("Agregações + GROUP BY + HAVING — resumo por moeda", """
        SELECT moeda, COUNT(*) AS quantidade,
               AVG(preco) AS media_preco,
               MIN(preco) AS menor_preco,
               MAX(preco) AS maior_preco,
               SUM(preco) AS soma_total
        FROM preco_regional
        GROUP BY moeda
        HAVING AVG(preco) > 50.00
        ORDER BY moeda
    """, ()),
    "17": ("Subconsulta + AVG — jogos acima do preço médio base", """
        SELECT titulo, preco
        FROM jogo
        WHERE preco > (SELECT AVG(preco) FROM jogo)
        ORDER BY preco DESC
    """, ()),
    "18": ("IN — jogos com preço regional em BRL", """
        SELECT titulo FROM jogo
        WHERE id_jogo IN (
            SELECT id_jogo FROM preco_regional WHERE moeda = 'BRL'
        )
        ORDER BY titulo
    """, ()),
    "19": ("SOME — preço base maior que algum preço regional em USD", """
        SELECT titulo, preco FROM jogo
        WHERE preco > SOME (
            SELECT preco FROM preco_regional WHERE moeda = 'USD'
        )
        ORDER BY preco DESC
    """, ()),
    "20": ("ALL — preço base maior ou igual a todos os preços regionais", """
        SELECT titulo, preco FROM jogo
        WHERE preco >= ALL (SELECT preco FROM preco_regional)
        ORDER BY titulo
    """, ()),
    "21": ("EXISTS — jogos com pelo menos uma categoria", """
        SELECT j.titulo FROM jogo AS j
        WHERE EXISTS (
            SELECT 1 FROM jogo_categoria AS jc
            WHERE jc.id_jogo = j.id_jogo
        )
        ORDER BY j.titulo
    """, ()),
    "22": ("Função de janela — média regional por moeda", """
        SELECT id_jogo, pais, moeda, preco,
               AVG(preco) OVER (PARTITION BY moeda) AS media_por_moeda
        FROM preco_regional
        ORDER BY moeda, id_jogo, pais
    """, ()),
    "23": ("ORDER BY DESC — jogos do mais caro ao mais barato", """
        SELECT titulo, preco FROM jogo ORDER BY preco DESC
    """, ()),
    "24": ("Consulta de categorias por jogo — múltiplos JOINs", """
        SELECT j.titulo, c.nome_categoria
        FROM jogo AS j
        INNER JOIN jogo_categoria AS jc ON jc.id_jogo = j.id_jogo
        INNER JOIN categoria AS c ON c.id_categoria = jc.id_categoria
        ORDER BY j.titulo, c.nome_categoria
    """, ()),
    "25": ("Consulta de desenvolvedoras por jogo — múltiplos JOINs", """
        SELECT j.titulo, d.nome AS desenvolvedora
        FROM jogo AS j
        INNER JOIN jogo_desenvolvedora AS jd ON jd.id_jogo = j.id_jogo
        INNER JOIN desenvolvedora AS d
            ON d.id_desenvolvedora = jd.id_desenvolvedora
        ORDER BY j.titulo, d.nome
    """, ()),
    "26": ("WITH RECURSIVE — demonstração de recursão sobre IDs de categoria", """
        WITH RECURSIVE hierarquia_categorias AS (
            SELECT id_categoria, nome_categoria, 1 AS nivel
            FROM categoria
            WHERE id_categoria = 1
            UNION ALL
            SELECT c.id_categoria, c.nome_categoria, hc.nivel + 1
            FROM categoria AS c
            INNER JOIN hierarquia_categorias AS hc
                ON c.id_categoria = hc.id_categoria + 1
            WHERE hc.nivel < 3
        )
        SELECT * FROM hierarquia_categorias ORDER BY nivel
    """, ()),
}


def executar_consulta(cursor, conexao, opcao):
    titulo, sql, parametros = CONSULTAS[opcao]
    print(f"\n--- {titulo} ---")
    if parametros == "like":
        trecho = ler_texto("Trecho do título a procurar: ")
        executar(cursor, conexao, """
            SELECT titulo FROM jogo WHERE titulo LIKE ? ORDER BY titulo
        """, ("%" + trecho + "%",))
    elif parametros == "between":
        minimo = ler_decimal("Preço mínimo: ")
        maximo = ler_decimal("Preço máximo: ")
        if minimo > maximo:
            print("O preço mínimo não pode superar o máximo.")
            return
        executar(cursor, conexao, """
            SELECT titulo, preco FROM jogo
            WHERE preco BETWEEN ? AND ?
            ORDER BY preco
        """, (minimo, maximo))
    else:
        executar(cursor, conexao, sql, parametros)


def menu_cadastros(cursor, conexao):
    opcoes = {
        "1": ("Cadastrar franquia", inserir_franquia),
        "2": ("Cadastrar publicadora", inserir_publicadora),
        "3": ("Cadastrar jogo", inserir_jogo),
        "4": ("Cadastrar categoria", inserir_categoria),
        "5": ("Cadastrar preço regional", inserir_preco_regional),
        "6": ("Associar jogo a categoria", inserir_jogo_categoria),
        "7": ("Associar jogo a desenvolvedora", inserir_jogo_desenvolvedora),
        "8": ("Cadastrar desenvolvedora", inserir_desenvolvedora),
    }
    while True:
        print("\n=== CADASTROS ===")
        for chave, (nome, _) in opcoes.items():
            print(f"[{chave}] {nome}")
        print("[0] Voltar ao menu principal")
        escolha = input("Opção: ").strip()
        if escolha == "0":
            return
        if escolha in opcoes:
            try:
                opcoes[escolha][1](cursor, conexao)
            except (pyodbc.Error, ValueError) as erro:
                conexao.rollback()
                print(f"Não foi possível concluir o cadastro: {erro}")
        else:
            print("Opção inválida.")


def menu_consultas(cursor, conexao):
    while True:
        print("\n=== CONSULTAS SQL ===")
        for chave, (nome, _, _) in CONSULTAS.items():
            print(f"[{chave}] {nome}")
        print("[0] Voltar ao menu principal")
        escolha = input("Consulta desejada: ").strip()
        if escolha == "0":
            return
        if escolha in CONSULTAS:
            executar_consulta(cursor, conexao, escolha)
        else:
            print("Opção inválida.")


def main():
    try:
        conexao = conectar()
    except pyodbc.Error as erro:
        print("\nNão foi possível conectar ao PostgreSQL via ODBC.")
        print(f"Detalhes: {erro}")
        print("\nConfira se o serviço PostgreSQL está ativo, se o banco")
        print("'plataforma_jogos' existe e se o driver ODBC do PostgreSQL")
        print("está instalado com o nome configurado em PGODBC_DRIVER.")
        return

    cursor = conexao.cursor()
    try:
        while True:
            print("\n====== PLATAFORMA DE JOGOS ======")
            print("[1] Cadastrar dados")
            print("[2] Executar consultas SQL demonstrativas")
            print("[0] Encerrar")
            escolha = input("Opção: ").strip()

            if escolha == "1":
                menu_cadastros(cursor, conexao)
            elif escolha == "2":
                menu_consultas(cursor, conexao)
            elif escolha == "0":
                print("Encerrando aplicação.")
                break
            else:
                print("Opção inválida. Escolha 1, 2 ou 0.")
    except (KeyboardInterrupt, EOFError):
        print("\nAplicação encerrada.")
    finally:
        cursor.close()
        conexao.close()


if __name__ == "__main__":
    main()
