"""Jalankan dari folder proyek: python -m unittest tests.test_streamlit"""

import json
import re
import unittest

from streamlit.testing.v1 import AppTest

from app import create_app


def tidy(html):
    return re.sub(r"Selesai dalam \d+ milidetik", "", html).replace('"/static/', '"')


class StreamlitApp(unittest.TestCase):
    """Halaman yang dikirim ke Streamlit harus sama dengan halaman Flask."""

    @classmethod
    def setUpClass(cls):
        cls.flask = create_app().test_client()

    def test_same_pages(self):
        for query in ({}, {"q": "gaji guru", "method": "compare", "k": "10"},
                      {"q": "zzqx", "method": "bm25"}, {"q": "<script>alert(1)</script>"}):
            with self.subTest(query):
                app = AppTest.from_file("../streamlit_app.py", default_timeout=180)
                for key, value in query.items():
                    app.query_params[key] = value
                app.run()
                self.assertFalse(app.exception)
                page = json.loads(app.get("component_instance")[0].proto.json_args)
                self.assertEqual(page["status"], 200)
                self.assertEqual(tidy(page["html"]),
                                 tidy(self.flask.get("/", query_string=query).get_data(as_text=True)))


if __name__ == "__main__":
    unittest.main()
