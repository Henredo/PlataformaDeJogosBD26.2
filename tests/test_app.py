import unittest
from decimal import Decimal

from app import consulta_avancada, consulta_relacoes, validar_entidade, validar_jogo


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
        for tipo, operador in (("search", "ILIKE"), ("search-like", "LIKE")):
            with self.subTest(tipo=tipo):
                sql, parametros = consulta_avancada(tipo, termo)
                self.assertIn(f"{operador} ?", sql)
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


if __name__ == "__main__":
    unittest.main()
