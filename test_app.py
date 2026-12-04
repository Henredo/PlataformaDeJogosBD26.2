import unittest
from decimal import Decimal

from app import (
    consulta_atualizacao_entidade,
    consulta_avancada,
    consulta_exclusao_entidade,
    consulta_relacoes,
    validar_entidade,
    validar_jogo,
    validar_preco_regional,
)


class ValidarJogoTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "titulo": "  Hollow Knight  ",
            "preco": "46.99",
            "data_lancamento": "2017-02-24",
            "id_publicadora": "1",
            "categorias": ["2", "2", "3"],
            "desenvolvedoras": ["1"],
        }

    def test_normalizes_text_and_deduplicates_associations(self):
        jogo = validar_jogo(self.payload)

        self.assertEqual(jogo[0], "Hollow Knight")
        self.assertEqual(jogo[1], Decimal("46.99"))
        self.assertEqual(jogo[7], [2, 3])
        self.assertEqual(jogo[8], [1])

    def test_rejects_empty_title_and_invalid_price(self):
        for campo, valor in (("titulo", "  "), ("preco", "-1"), ("preco", "1.999")):
            with self.subTest(campo=campo, valor=valor):
                payload = {**self.payload, campo: valor}
                with self.assertRaises(ValueError):
                    validar_jogo(payload)

    def test_rejects_invalid_date_and_non_list_associations(self):
        for campo, valor in (("data_lancamento", "31-12-2020"), ("categorias", "2")):
            with self.subTest(campo=campo, valor=valor):
                payload = {**self.payload, campo: valor}
                with self.assertRaises(ValueError):
                    validar_jogo(payload)

    def test_rejects_missing_or_invalid_publisher_id(self):
        for valor in (None, "0", True):
            with self.subTest(valor=valor):
                payload = {**self.payload, "id_publicadora": valor}
                with self.assertRaises(ValueError):
                    validar_jogo(payload)


class ConsultaAvancadaTests(unittest.TestCase):
    def test_search_uses_a_parameter_instead_of_interpolating_user_input(self):
        termo = "' OR 1=1 --"
        sql, parametros = consulta_avancada("search", termo)

        self.assertIn("ILIKE ?", sql)
        self.assertEqual(parametros, (f"%{termo}%",))

    def test_price_range_and_quantified_subqueries(self):
        sql, parametros = consulta_avancada("price-range", "10.50,200")
        self.assertIn("BETWEEN ? AND ?", sql)
        self.assertEqual(parametros, (Decimal("10.50"), Decimal("200")))

        sql, parametros = consulta_avancada("some-regional", "brl")
        self.assertIn("> SOME", sql)
        self.assertEqual(parametros, ("BRL",))

    def test_invalid_queries_and_currency_are_rejected(self):
        for tipo, valor in (("raw-sql", ""), ("all-regional", "BR")):
            with self.subTest(tipo=tipo):
                with self.assertRaises(ValueError):
                    consulta_avancada(tipo, valor)

    def test_builds_join_for_selected_related_tables(self):
        sql, parametros = consulta_relacoes("categoria", "jogo_categoria", "left")

        self.assertIn("LEFT JOIN jogo_categoria", sql)
        self.assertIn("ON a.id_categoria = b.id_categoria", sql)
        self.assertEqual(parametros, ())

    def test_rejects_unrelated_or_untrusted_tables_and_supports_cross_join(self):
        with self.assertRaises(ValueError):
            consulta_relacoes("jogo", "categoria", "inner")
        with self.assertRaises(ValueError):
            consulta_relacoes("jogo; DROP TABLE jogo", "publicadora", "inner")

        sql, _ = consulta_relacoes("jogo", "auditoria_jogos", "cross")
        self.assertIn("CROSS JOIN auditoria_jogos", sql)
        self.assertNotIn(" ON ", sql)


class ValidarEntidadeTests(unittest.TestCase):
    def test_builds_parameterized_insert_for_new_references(self):
        sql, parametros, entidade = validar_entidade(
            "publishers", {"nome": "  Estúdio Novo ", "pais": " BR ", "site": ""}
        )

        self.assertIn("VALUES (?, ?, ?)", sql)
        self.assertEqual(parametros, ("Estúdio Novo", "BR", None))
        self.assertEqual(entidade, "Publicadora")

    def test_validates_each_reference_name_length_and_type(self):
        with self.assertRaises(ValueError):
            validar_entidade("categories", {"nome": "x" * 41})
        with self.assertRaises(ValueError):
            validar_entidade("franchises", {"nome": "  "})
        with self.assertRaises(ValueError):
            validar_entidade("unknown", {"nome": "Nome"})


class EdicaoExclusaoEntidadeTests(unittest.TestCase):
    def test_builds_parameterized_update_for_each_reference_type(self):
        casos = {
            "publishers": ("UPDATE publicadora SET nome = ?, pais = ?, site = ? WHERE id_publicadora = ?",
                           {"nome": " Nova ", "pais": "BR", "site": ""}, ("Nova", "BR", None, 7)),
            "franchises": ("UPDATE franquia SET nome = ? WHERE id_franquia = ?",
                           {"nome": "Saga"}, ("Saga", 7)),
            "developers": ("UPDATE desenvolvedora SET nome = ?, pais = ?, site = ? WHERE id_desenvolvedora = ?",
                           {"nome": "Dev", "pais": None, "site": "https://x.com"}, ("Dev", None, "https://x.com", 7)),
            "categories": ("UPDATE categoria SET nome_categoria = ?, descricao = ? WHERE id_categoria = ?",
                           {"nome": "RPG", "descricao": "Jogos de interpretação"}, ("RPG", "Jogos de interpretação", 7)),
        }
        for tipo, (trecho, dados, esperado) in casos.items():
            with self.subTest(tipo=tipo):
                sql, parametros, _ = consulta_atualizacao_entidade(tipo, 7, dados)
                self.assertIn(trecho, sql)
                self.assertIn("RETURNING", sql)
                self.assertEqual(parametros, esperado)

    def test_update_reuses_creation_validation(self):
        with self.assertRaises(ValueError):
            consulta_atualizacao_entidade("categories", 1, {"nome": "x" * 41})
        with self.assertRaises(ValueError):
            consulta_atualizacao_entidade("publishers", 1, {"nome": "  "})
        with self.assertRaises(ValueError):
            consulta_atualizacao_entidade("games", 1, {"nome": "Nome"})

    def test_builds_parameterized_delete_and_rejects_unknown_type(self):
        sql, parametros, rotulo = consulta_exclusao_entidade("publishers", 3)
        self.assertIn("DELETE FROM publicadora WHERE id_publicadora = ?", sql)
        self.assertEqual(parametros, (3,))
        self.assertEqual(rotulo, "Publicadora")
        with self.assertRaises(ValueError):
            consulta_exclusao_entidade("jogo; DROP TABLE jogo", 1)


class ValidarPrecoRegionalTests(unittest.TestCase):
    def test_normalizes_country_currency_and_price(self):
        resultado = validar_preco_regional({"pais": " br ", "moeda": "brl", "preco": "29.90"}, 5)
        self.assertEqual(resultado, (5, "BR", "BRL", Decimal("29.90")))

    def test_uses_id_from_payload_when_not_given(self):
        resultado = validar_preco_regional({"id_jogo": "3", "pais": "US", "moeda": "USD", "preco": "0"})
        self.assertEqual(resultado[0], 3)

    def test_rejects_invalid_values(self):
        base = {"id_jogo": 1, "pais": "BR", "moeda": "BRL", "preco": "10"}
        for campo, valor in (("pais", "BRA"), ("pais", "1A"), ("moeda", "BR"), ("moeda", "B1L"),
                             ("preco", "-1"), ("preco", "1.999"), ("preco", "abc"), ("id_jogo", "0")):
            with self.subTest(campo=campo, valor=valor):
                with self.assertRaises(ValueError):
                    validar_preco_regional({**base, campo: valor})


if __name__ == "__main__":
    unittest.main()
