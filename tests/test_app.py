import unittest
from decimal import Decimal

from app import validar_jogo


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


if __name__ == "__main__":
    unittest.main()
