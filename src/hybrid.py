"""Reciprocal Rank Fusion: menggabungkan peringkat, bukan skor mentah.

BM25 dan cosine punya skala berbeda, jadi yang dijumlahkan adalah 1 / (k + peringkat).
"""

RRF_K = 60
RRF_DEPTH = 50


def reciprocal_rank_fusion(rankings, k=RRF_K, depth=RRF_DEPTH):
    """rankings: daftar urutan doc_id. Hanya `depth` teratas tiap daftar yang dipakai."""
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking[:depth], start=1):
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (k + rank)
    return scores
