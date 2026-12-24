"""Jalankan dari folder proyek: python -m unittest tests.test_streamlit"""

import unittest

from streamlit.testing.v1 import AppTest

from src.search_engine import METHODS


class StreamlitApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = AppTest.from_file("../streamlit_app.py", default_timeout=180).run()

    def search(self, query, method):
        self.app.text_input(key="query").set_value(query)
        self.app.segmented_control(key="method").set_value(method)
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)
        return " ".join(block.proto.body for block in self.app.get("html"))

    def test_search(self):
        for method in METHODS:
            with self.subTest(method):
                page = self.search("gaji guru", method)
                self.assertIn(METHODS[method], page)
                self.assertEqual(page.count('class="t-card"'), 5)

    def test_compare(self):
        self.assertEqual(self.search("gaji guru", "compare").count('class="t-card"'), 20)

    def test_no_match_and_escaping(self):
        self.assertIn("Tidak ada artikel", self.search("zzqx", "bm25"))
        self.assertNotIn("<script>", self.search("<script>alert(1)</script>", "hybrid"))

    def test_empty_query(self):
        self.assertNotIn("t-card\"", self.search("", "hybrid"))


if __name__ == "__main__":
    unittest.main()
