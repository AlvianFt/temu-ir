"""BM25 dengan IDF positif, k1=1.2, dan b=0.75."""

import math


class BM25:
    def __init__(self, index, k1=1.2, b=0.75):
        if k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("k1 harus > 0 dan b harus antara 0 dan 1.")
        self.index = index
        self.k1 = k1
        self.b = b
        self.idf = {
            term: math.log(1 + (index.document_count - len(postings) + 0.5)
                           / (len(postings) + 0.5))
            for term, postings in index.postings.items()
        }

    def score(self, query_tokens, candidates):
        scores = {}
        if not self.index.average_length:
            return scores

        for doc_id in candidates:
            length = self.index.lengths[doc_id]
            normalization = 1 - self.b + self.b * length / self.index.average_length
            score = 0.0
            # Query term dihitung sekali. Ini varian BM25 untuk query pendek.
            for term in sorted(set(query_tokens)):
                frequency = self.index.term_frequencies[doc_id].get(term, 0)
                if frequency:
                    saturation = frequency * (self.k1 + 1) / (
                        frequency + self.k1 * normalization
                    )
                    score += self.idf[term] * saturation
            if score > 0:
                scores[doc_id] = score
        return scores
