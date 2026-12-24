"""Jalankan: python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app  # noqa: E402
from src.dataset import load_dataset  # noqa: E402
from src.evaluation import load_ground_truth, retrieval_metrics  # noqa: E402
from src.hybrid import reciprocal_rank_fusion  # noqa: E402
from src.search_engine import METHODS, SearchEngine  # noqa: E402
from src.semantic import split_chunks, split_sentences  # noqa: E402


class PureFunctions(unittest.TestCase):
    def test_chunks_cover_every_word_once_overlap_removed(self):
        words = [str(i) for i in range(500)]
        chunks = split_chunks(" ".join(words), 180, 40)
        rebuilt = chunks[0].split() + [w for c in chunks[1:] for w in c.split()[40:]]
        self.assertEqual(rebuilt, words)
        self.assertEqual(split_chunks("satu https://x.co/a dua"), ["satu dua"])
        self.assertEqual(len(split_chunks("kata " * 180)), 1)

    def test_sentences_drop_cut_edges(self):
        chunk = 'sisa kalimat lama. Suara.com - Atap kelas itu ambruk kemarin. "Kami belajar di musala," kata guru. Siswa lalu'
        self.assertEqual(split_sentences(chunk),
                         ["Atap kelas itu ambruk kemarin.", '"Kami belajar di musala," kata guru.'])
        self.assertEqual(split_sentences("satu potongan saja"), ["satu potongan saja"])

    def test_rrf_by_hand(self):
        scores = reciprocal_rank_fusion([["A", "B"], ["B", "C"]], k=60, depth=50)
        self.assertAlmostEqual(scores["B"], 1 / 62 + 1 / 61)
        self.assertAlmostEqual(scores["A"], 1 / 61)
        self.assertNotIn("B", reciprocal_rank_fusion([["A", "B"]], depth=1))

    def test_metrics_by_hand(self):
        m = retrieval_metrics(["x", "A", "B", "y", "z"], {"A", "B", "C"}, 5)
        self.assertEqual((m["hits"], m["precision"], m["mrr"]), (2, 0.4, 0.5))
        self.assertAlmostEqual(m["recall"], 2 / 3)
        self.assertAlmostEqual(m["map"], (1 / 2 + 2 / 3) / 3)
        self.assertEqual(retrieval_metrics(["A"], {"A"}, 5)["map"], 1)


class Search(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = SearchEngine(load_dataset()[0])
        cls.client = create_app(cls.engine).test_client()

    def test_embeddings(self):
        semantic = self.engine.semantic
        self.assertEqual(set(semantic.chunk_docs), set(self.engine.documents))
        np.testing.assert_allclose(np.linalg.norm(semantic.embeddings, axis=1), 1, atol=1e-4)
        lengths = [len(x) for x in semantic.model.tokenizer(semantic.passages)["input_ids"]]
        self.assertLessEqual(max(lengths), semantic.model.max_seq_length)

    def test_ranking_order_and_determinism(self):
        for method in METHODS:
            first = self.engine.search("gaji guru", method, 10)["results"]
            scores = [r["score"] for r in first]
            self.assertEqual(len(first), 10)
            self.assertEqual(scores, sorted(scores, reverse=True))
            again = self.engine.search("gaji guru", method, 10)["results"]
            self.assertEqual([r["doc_id"] for r in first], [r["doc_id"] for r in again])

    def test_excerpts_do_not_change_ranking(self):
        for method in METHODS:
            plain = self.engine.search("sekolah rusak", method, 10)["results"]
            shown = self.engine.search("sekolah rusak", method, 10, excerpts=True)["results"]
            self.assertEqual([(r["doc_id"], r["score"]) for r in plain], [(r["doc_id"], r["score"]) for r in shown])
            self.assertTrue(all(r["snippet"] for r in shown))

    def test_words_outside_collection(self):
        query = "zzqx wvut"
        self.assertEqual(self.engine.search(query, "bm25")["results"], [])
        hybrid = [r["doc_id"] for r in self.engine.search(query, "hybrid")["results"]]
        semantic = [r["doc_id"] for r in self.engine.search(query, "semantic")["results"]]
        self.assertEqual(hybrid, semantic)

    def test_ground_truth(self):
        queries, relevant, _ = load_ground_truth(self.engine.documents)
        self.assertEqual(len(queries), 20)
        for i in range(1, 11):
            self.assertTrue(relevant[f"Q{i:02d}"])
            self.assertEqual(relevant[f"Q{i:02d}"], relevant[f"Q{i + 10:02d}"])

    def test_pages(self):
        for url in ["/", "/?q=gaji+guru&method=compare&k=10", "/?q=zzqx&method=tfidf",
                    "/?q=%3Cscript%3E&method=salah", "/cara-kerja", "/cara-kerja?q=zzqx",
                    "/evaluasi", "/evaluasi?k=10&query_id=Q16", "/evaluasi?query_id=Q18", "/evaluasi?query_id=Q01", "/evaluasi?query_id=salah"]:
            with self.subTest(url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("“<script>", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
