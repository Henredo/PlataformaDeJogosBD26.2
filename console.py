"""Menu interativo de terminal da Plataforma de Jogos.

Reutiliza as mesmas funções de validação, consulta e gravação da API web (app.py),
então terminal e interface web seguem exatamente as mesmas regras.

Uso:
    python console.py
"""
from __future__ import annotations

import sys

from app import (
    CONSULTAS_LISTA_ENTIDADES,
    ENTIDADES,
    TABELAS_CONSULTA,
    TIPOS_JUNCAO,
    consulta_atualizacao_entidade,
    consulta_avancada,
    consulta_exclusao_entidade,
    consulta_relacoes,
    executar,
    inteiro_positivo,
    salvar_jogo_no_banco,
    validar_entidade,
    validar_jogo,
    validar_preco_regional,
)

CONSULTAS_SEM_PARAMETRO = [
    ("distinct-currencies", "Moedas distintas (DISTINCT)"),
    ("games-without-category", "Jogos sem categoria (NOT EXISTS)"),
    ("above-average", "Jogos acima do preço médio (subconsulta)"),
    ("join-inner", "INNER JOIN"),
    ("join-left", "LEFT JOIN"),
    ("join-right", "RIGHT JOIN"),
    ("join-full", "FULL JOIN"),
    ("join-natural", "NATURAL JOIN"),
    ("join-cross", "CROSS JOIN"),
    ("set-union", "UNION"),
    ("set-union-all", "UNION ALL"),
    ("set-intersect", "INTERSECT"),
    ("set-except", "EXCEPT"),
    ("stats-categories", "Estatísticas por categoria (GROUP BY)"),
    ("stats-currencies", "Estatísticas por moeda"),
    ("stats-rollup", "ROLLUP"),
    ("stats-cube", "CUBE"),
    ("case-prices", "Faixas de preço (CASE)"),
    ("cte-publishers", "CTE por publicadora"),
    ("window-prices", "Função de janela (ranking de preços)"),
    ("recursive-years", "CTE recursiva (anos)"),
    ("view-catalog", "View: catálogo de jogos"),
    ("view-regional", "View: preços regionais"),
    ("view-categories", "View: resumo por categoria"),
    ("materialized-catalog", "View materializada: estatísticas do catálogo"),
    ("materialized-categories", "View materializada: jogos por categoria"),
    ("audit-log", "Auditoria de exclusões"),
    ("metadata-indexes", "Metadados: índices do banco"),
]

CONSULTAS_COM_PARAMETRO = [
    ("search", "Busca por título", "Termo de busca: "),
    ("price-range", "Faixa de preço", "Faixa mínimo,máximo (ex.: 10,100): "),
    ("games-with-regional-price", "Jogos com preço regional em uma moeda", "Moeda (ex.: BRL): "),
    ("some-regional", "Preço base > SOME preço regional", "Moeda (ex.: BRL): "),
    ("all-regional", "Preço base >= ALL preços regionais", "Moeda (ex.: BRL): "),
    ("function-search", "Função armazenada fn_listar_jogos", "Termo de busca (vazio = todos): "),
    ("function-publisher-count", "Função armazenada: jogos da publicadora", "ID da publicadora: "),
]


def mostrar_tabela(registros: list[dict], titulo: str) -> None:
    print(f"\n=== {titulo} ===")
    if not registros:
        print("Nenhum registro retornado.")
        return
    colunas = list(registros[0].keys())
    linhas = [["NULL" if r[c] is None else str(r[c]) for c in colunas] for r in registros]
    larguras = [min(40, max(len(c), *(len(l[i]) for l in linhas))) for i, c in enumerate(colunas)]

    def formatar(valores):
        return " | ".join(v[:larguras[i]].ljust(larguras[i]) for i, v in enumerate(valores))

    print(formatar(colunas))
    print("-+-".join("-" * l for l in larguras))
    for linha in linhas:
        print(formatar(linha))
    print(f"({len(registros)} registro(s))")


def ler(texto: str, padrao: str = "") -> str:
    valor = input(texto).strip()
    return valor or padrao


def escolher(titulo: str, opcoes: list[tuple[int, str]]) -> list[int]:
    """Mostra uma lista de (id, nome) e lê IDs separados por vírgula."""
    print(f"\n{titulo}")
    for identificador, nome in opcoes:
        print(f"  {identificador:>4} - {nome}")
    bruto = ler("IDs separados por vírgula (Enter para nenhum): ")
    if not bruto:
        return []
    return [inteiro_positivo(parte.strip(), "ID") for parte in bruto.split(",")]


def listar_jogos() -> None:
    mostrar_tabela(
        executar(
            "SELECT id_jogo, titulo, preco, data_lancamento, classificacao, publicadora, categorias "
            "FROM vw_catalogo_jogos ORDER BY titulo",
            retornar=True,
        ),
        "Catálogo de jogos",
    )


def buscar_jogos() -> None:
    termo = ler("Título (ou parte dele): ")
    sql, params = consulta_avancada("search", termo)
    mostrar_tabela(executar(f"{sql}\nLIMIT 500", params, True), f"Busca por '{termo}'")


def detalhar_jogo() -> None:
    id_jogo = inteiro_positivo(ler("ID do jogo: "), "ID do jogo")
    jogo = executar("SELECT * FROM vw_catalogo_jogos WHERE id_jogo = ?", (id_jogo,), True)
    if not jogo:
        print("Jogo não encontrado.")
        return
    print()
    for chave, valor in jogo[0].items():
        print(f"{chave:>16}: {'—' if valor in (None, '') else valor}")
    regionais = executar(
        "SELECT pais, moeda, preco FROM preco_regional WHERE id_jogo = ? ORDER BY pais",
        (id_jogo,), True,
    )
    if regionais:
        mostrar_tabela(regionais, "Preços regionais")


def coletar_dados_jogo(atual: dict | None = None) -> dict:
    atual = atual or {}

    def campo(rotulo: str, chave: str) -> str:
        padrao = "" if atual.get(chave) is None else str(atual[chave])
        sufixo = f" [{padrao}]" if padrao else ""
        return ler(f"{rotulo}{sufixo}: ", padrao)

    publicadoras = executar("SELECT id_publicadora, nome FROM publicadora ORDER BY nome", retornar=True)
    franquias = executar("SELECT id_franquia, nome FROM franquia ORDER BY nome", retornar=True)
    categorias = executar("SELECT id_categoria, nome_categoria FROM categoria ORDER BY nome_categoria", retornar=True)
    desenvolvedoras = executar("SELECT id_desenvolvedora, nome FROM desenvolvedora ORDER BY nome", retornar=True)

    dados = {
        "titulo": campo("Título", "titulo"),
        "preco": campo("Preço (ex.: 49.90)", "preco"),
        "data_lancamento": campo("Lançamento (AAAA-MM-DD)", "data_lancamento"),
        "classificacao": campo("Classificação", "classificacao"),
        "descricao": campo("Descrição", "descricao"),
    }
    print("\nPublicadoras:")
    for p in publicadoras:
        print(f"  {p['id_publicadora']:>4} - {p['nome']}")
    dados["id_publicadora"] = campo("ID da publicadora", "id_publicadora")
    print("\nFranquias (Enter = jogo independente):")
    for f in franquias:
        print(f"  {f['id_franquia']:>4} - {f['nome']}")
    dados["id_franquia"] = campo("ID da franquia", "id_franquia")
    dados["categorias"] = escolher(
        "Categorias:", [(c["id_categoria"], c["nome_categoria"]) for c in categorias]
    )
    dados["desenvolvedoras"] = escolher(
        "Desenvolvedoras:", [(d["id_desenvolvedora"], d["nome"]) for d in desenvolvedoras]
    )
    return dados


def cadastrar_jogo() -> None:
    dados = validar_jogo(coletar_dados_jogo())
    id_jogo = salvar_jogo_no_banco(None, dados)
    print(f"\nJogo cadastrado com ID {id_jogo}.")


def editar_jogo() -> None:
    id_jogo = inteiro_positivo(ler("ID do jogo a editar: "), "ID do jogo")
    existente = executar(
        "SELECT titulo, preco, data_lancamento, classificacao, descricao, id_publicadora, id_franquia "
        "FROM jogo WHERE id_jogo = ?", (id_jogo,), True,
    )
    if not existente:
        print("Jogo não encontrado.")
        return
    print("Pressione Enter para manter o valor entre colchetes. "
          "Categorias e desenvolvedoras são redefinidas.")
    dados = validar_jogo(coletar_dados_jogo(existente[0]))
    if salvar_jogo_no_banco(id_jogo, dados) is None:
        print("Jogo não encontrado.")
    else:
        print(f"\nJogo {id_jogo} atualizado.")


def excluir_jogo() -> None:
    id_jogo = inteiro_positivo(ler("ID do jogo a excluir: "), "ID do jogo")
    alvo = executar("SELECT titulo FROM jogo WHERE id_jogo = ?", (id_jogo,), True)
    if not alvo:
        print("Jogo não encontrado.")
        return
    if ler(f"Excluir '{alvo[0]['titulo']}'? (s/N): ").lower() != "s":
        print("Operação cancelada.")
        return
    executar("DELETE FROM jogo WHERE id_jogo = ?", (id_jogo,))
    print("Jogo excluído (a exclusão foi registrada na auditoria).")


def consultas_avancadas() -> None:
    itens = [(tipo, nome, None) for tipo, nome in CONSULTAS_SEM_PARAMETRO]
    itens += [(tipo, nome, pergunta) for tipo, nome, pergunta in CONSULTAS_COM_PARAMETRO]
    itens.append(("custom-relations", "Junção entre duas relações à escolha", None))
    print("\n--- Laboratório SQL ---")
    for numero, (_, nome, _) in enumerate(itens, start=1):
        print(f"{numero:>3}. {nome}")
    escolha = ler("\nNúmero da consulta (Enter para voltar): ")
    if not escolha:
        return
    if not escolha.isdigit() or not 1 <= int(escolha) <= len(itens):
        print("Opção inválida.")
        return
    tipo, nome, pergunta = itens[int(escolha) - 1]
    if tipo == "custom-relations":
        print("Relações disponíveis:", ", ".join(sorted(TABELAS_CONSULTA)))
        print("Tipos de junção:", ", ".join(sorted(TIPOS_JUNCAO)))
        sql, params = consulta_relacoes(
            ler("Relação A: "), ler("Relação B: "), ler("Tipo de junção: ").lower()
        )
    else:
        sql, params = consulta_avancada(tipo, ler(pergunta) if pergunta else "")
    mostrar_tabela(executar(f"{sql}\nLIMIT 500", params, True), nome)


def precos_regionais() -> None:
    id_jogo = inteiro_positivo(ler("ID do jogo: "), "ID do jogo")
    jogo = executar("SELECT titulo, preco FROM jogo WHERE id_jogo = ?", (id_jogo,), True)
    if not jogo:
        print("Jogo não encontrado.")
        return
    print(f"\n{jogo[0]['titulo']} — preço base: {jogo[0]['preco']}")
    mostrar_tabela(
        executar("SELECT pais, moeda, preco FROM preco_regional WHERE id_jogo = ? ORDER BY pais",
                 (id_jogo,), True),
        "Preços regionais",
    )
    print("\n1. Salvar (criar ou atualizar)   2. Excluir")
    acao = ler("Ação (Enter para voltar): ")
    if acao == "1":
        dados = {
            "pais": ler("País (2 letras, ex.: BR): "),
            "moeda": ler("Moeda (3 letras, ex.: BRL): "),
            "preco": ler("Preço: "),
        }
        _, pais, moeda, preco = validar_preco_regional(dados, id_jogo)
        executar("CALL pr_atualizar_preco_regional(?, ?, ?, ?)", (id_jogo, pais, moeda, preco))
        print("Preço regional salvo.")
    elif acao == "2":
        pais = ler("País do preço a excluir (2 letras): ").upper()
        if len(pais) != 2 or not pais.isalpha():
            raise ValueError("O país deve usar um código de duas letras.")
        apagado = executar(
            "DELETE FROM preco_regional WHERE id_jogo = ? AND pais = ? RETURNING pais",
            (id_jogo, pais), True,
        )
        print("Preço regional excluído." if apagado else "Preço regional não encontrado.")
    elif acao:
        print("Opção inválida.")


def atualizar_relatorios() -> None:
    executar("CALL pr_atualizar_relatorios()")
    print("Views materializadas atualizadas.")


def metricas() -> None:
    mostrar_tabela(
        executar(
            "SELECT COUNT(*) AS total_jogos, COALESCE(ROUND(AVG(preco), 2), 0) AS preco_medio, "
            "COUNT(DISTINCT id_publicadora) AS total_publicadoras FROM jogo",
            retornar=True,
        ),
        "Métricas do catálogo",
    )


ROTULOS_ENTIDADES = {
    "1": ("publishers", "Publicadoras"),
    "2": ("franchises", "Franquias"),
    "3": ("developers", "Desenvolvedoras"),
    "4": ("categories", "Categorias"),
}
CAMPOS_ENTIDADE = {
    "publishers": [("nome", "Nome"), ("pais", "País"), ("site", "Site")],
    "developers": [("nome", "Nome"), ("pais", "País"), ("site", "Site")],
    "franchises": [("nome", "Nome")],
    "categories": [("nome", "Nome"), ("descricao", "Descrição")],
}


def listar_entidades(tipo: str, titulo: str) -> list[dict]:
    registros = executar(CONSULTAS_LISTA_ENTIDADES[tipo], retornar=True)
    mostrar_tabela(registros, titulo)
    return registros


def gerenciar_cadastros() -> None:
    print("\nTipo de cadastro:")
    for numero, (_, nome) in ROTULOS_ENTIDADES.items():
        print(f"  {numero}. {nome}")
    escolha = ler("Escolha (Enter para voltar): ")
    if not escolha:
        return
    if escolha not in ROTULOS_ENTIDADES:
        print("Opção inválida.")
        return
    tipo, titulo = ROTULOS_ENTIDADES[escolha]
    coluna_id = ENTIDADES[tipo][1]
    rotulo = ENTIDADES[tipo][3]
    print("\n1. Listar   2. Cadastrar   3. Editar   4. Excluir")
    acao = ler("Ação (Enter para voltar): ")
    if acao == "1":
        listar_entidades(tipo, titulo)
    elif acao == "2":
        dados = {chave: ler(f"{nome}: ") for chave, nome in CAMPOS_ENTIDADE[tipo]}
        consulta, valores, _ = validar_entidade(tipo, dados)
        novo_id = executar(consulta, valores, retornar=True)[0][coluna_id]
        print(f"{rotulo} cadastrada com ID {novo_id}.")
    elif acao == "3":
        registros = listar_entidades(tipo, titulo)
        id_entidade = inteiro_positivo(ler("ID a editar: "), "ID do cadastro")
        atual = next((r for r in registros if r[coluna_id] == id_entidade), None)
        if atual is None:
            print(f"{rotulo} não encontrada.")
            return
        print("Pressione Enter para manter o valor entre colchetes.")
        dados = {}
        for chave, nome in CAMPOS_ENTIDADE[tipo]:
            coluna = "nome_categoria" if (tipo == "categories" and chave == "nome") else chave
            valor_atual = "" if atual.get(coluna) is None else str(atual[coluna])
            sufixo = f" [{valor_atual}]" if valor_atual else ""
            dados[chave] = ler(f"{nome}{sufixo}: ", valor_atual)
        consulta, valores, _ = consulta_atualizacao_entidade(tipo, id_entidade, dados)
        try:
            resultado = executar(consulta, valores, retornar=True)
        except Exception as erro:
            print(f"Não foi possível atualizar (nome duplicado ou dado inválido): {erro}")
            return
        print(f"{rotulo} atualizada." if resultado else f"{rotulo} não encontrada.")
    elif acao == "4":
        registros = listar_entidades(tipo, titulo)
        id_entidade = inteiro_positivo(ler("ID a excluir: "), "ID do cadastro")
        if not any(r[coluna_id] == id_entidade for r in registros):
            print(f"{rotulo} não encontrada.")
            return
        if ler("Confirma a exclusão? (s/N): ").lower() != "s":
            print("Operação cancelada.")
            return
        consulta, valores, _ = consulta_exclusao_entidade(tipo, id_entidade)
        try:
            executar(consulta, valores, retornar=True)
        except Exception as erro:
            print(f"Não é possível excluir: há jogos vinculados a este cadastro. ({erro})")
            return
        print(f"{rotulo} excluída.")
    elif acao:
        print("Opção inválida.")


ACOES = {
    "1": ("Listar jogos", listar_jogos),
    "2": ("Buscar jogos por título", buscar_jogos),
    "3": ("Detalhes de um jogo", detalhar_jogo),
    "4": ("Cadastrar jogo", cadastrar_jogo),
    "5": ("Editar jogo", editar_jogo),
    "6": ("Excluir jogo", excluir_jogo),
    "7": ("Laboratório SQL (consultas avançadas)", consultas_avancadas),
    "8": ("Preços regionais de um jogo (listar, salvar, excluir)", precos_regionais),
    "9": ("Atualizar views materializadas (procedure)", atualizar_relatorios),
    "10": ("Métricas do catálogo", metricas),
    "11": ("Gerenciar cadastros (publicadoras, franquias, desenvolvedoras, categorias)", gerenciar_cadastros),
}


def menu() -> None:
    while True:
        print("\n" + "=" * 60)
        print("   PLATAFORMA DE JOGOS — CONSOLE")
        print("=" * 60)
        for numero, (nome, _) in ACOES.items():
            print(f"{numero:>2}. {nome}")
        print(" 0. Sair")
        opcao = input("\nEscolha uma opção: ").strip()
        if opcao == "0":
            print("Encerrado.")
            return
        acao = ACOES.get(opcao)
        if acao is None:
            print("Opção inválida! Tente novamente.")
            continue
        try:
            acao[1]()
        except ValueError as erro:
            print(f"\nDado inválido: {erro}")
        except Exception as erro:  # erros de banco/ODBC não devem derrubar o menu
            print(f"\nErro ao executar a operação: {erro}")


if __name__ == "__main__":
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\nEncerrado.")
        sys.exit(0)
