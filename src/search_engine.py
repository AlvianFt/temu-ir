"""Penghubung query -> skor tiap metode -> ranking -> Top-k."""

import re

from .bm25 import BM25
from .hybrid import reciprocal_rank_fusion
from .indexing import InvertedIndex
from .preprocessing import preprocess
from .semantic import SemanticRetrieval
from .tfidf_retrieval import TFIDFRetrieval

METHODS = {"tfidf": "TF-IDF + Cosine", "bm25": "BM25",
           "semantic": "Semantic Search", "hybrid": "Hybrid Search"}


def shorten(text, width=230):
    text = " ".join(text.split())
    return text if len(text) <= width else text[:width].rsplit(" ", 1)[0] + "…"


def make_snippet(content, query, width=230):
    """Ambil cuplikan di sekitar kata query mentah jika ditemukan."""
    text = " ".join(content.split())
    positions = []
    for term in re.findall(r"[a-z0-9]+", query.lower()):
        if len(term) > 2:
            match = re.search(r"\b" + re.escape(term) + r"\b", text.lower())
            if match:
                positions.append(match.start())
    start = max(0, min(positions) - 55) if positions else 0
    if start and " " in text[start:start + 25]:
        start += text[start:start + 25].index(" ") + 1
    return ("…" if start else "") + shorten(text[start:], width)


def rank_ids(scores):
    """doc_id menjadi penentu urutan saat skor sama: hasil selalu konsisten."""
    return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))


class SearchEngine:
    def __init__(self, documents, semantic=None):
        self.documents = {document["doc_id"]: document for document in documents}
        self.index = InvertedIndex(documents)
        self.tfidf = TFIDFRetrieval(self.index)
        self.bm25 = BM25(self.index)
        self.semantic = semantic or SemanticRetrieval(documents)

    def search(self, query, method="hybrid", top_k=5, excerpts=False):
        """excerpts=True: cuplikan Semantic dan Hybrid memakai kalimat yang paling mirip query."""
        if method not in METHODS:
            raise ValueError(f"Metode harus salah satu dari {', '.join(METHODS)}.")
        if top_k < 1:
            raise ValueError("Top-k minimal 1.")
        tokens = preprocess(query)
        passages, sources = {}, {}
        if method in {"tfidf", "bm25", "hybrid"}:
            model = self.tfidf if method == "tfidf" else self.bm25
            scores = model.score(tokens, self.index.candidates(tokens))
        if method in {"semantic", "hybrid"}:
            semantic = self.semantic.score(query)
            passages = {doc_id: passage for doc_id, (_, passage) in semantic.items()}
            semantic_scores = {doc_id: score for doc_id, (score, _) in semantic.items()}
            if method == "semantic":
                scores = semantic_scores
            else:
                rankings = {"bm25": rank_ids(scores), "semantic": rank_ids(semantic_scores)}
                sources = {name: {doc_id: rank for rank, doc_id in enumerate(ids, 1)}
                           for name, ids in rankings.items()}
                scores = reciprocal_rank_fusion(rankings.values())

        ranked = rank_ids(scores)
        if excerpts and passages:
            top = ranked[:top_k]
            passages = dict(zip(top, self.semantic.excerpts(query, [passages[i] for i in top])))
        results = []
        for rank, doc_id in enumerate(ranked[:top_k], start=1):
            document = self.documents[doc_id]
            results.append({
                "rank": rank, "doc_id": doc_id, "title": document["title"],
                "url": document["url"], "score": scores[doc_id],
                "snippet": (shorten(passages[doc_id], 420 if excerpts else 230) if doc_id in passages
                            else make_snippet(document["content"], query)),
                "bm25_rank": sources.get("bm25", {}).get(doc_id),
                "semantic_rank": sources.get("semantic", {}).get(doc_id),
            })
        return {"query": query, "tokens": tokens, "results": results,
                "total_hits": len(ranked),
                "unknown_terms": sorted(set(tokens) - set(self.index.postings))}
