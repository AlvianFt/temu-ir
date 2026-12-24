"""TF-IDF dan cosine similarity ditulis langsung tanpa library ranking."""

import math
from collections import Counter


def vector_norm(vector):
    return math.sqrt(sum(weight ** 2 for weight in vector.values()))


class TFIDFRetrieval:
    def __init__(self, index):
        self.index = index
        # IDF smoothing; vocabulary hanya berasal dari koleksi dokumen.
        self.idf = {
            term: math.log((1 + index.document_count) / (1 + len(postings))) + 1
            for term, postings in index.postings.items()
        }
        self.document_vectors = {}
        self.document_norms = {}
        for doc_id, frequencies in index.term_frequencies.items():
            vector = self.make_vector(frequencies)
            self.document_vectors[doc_id] = vector
            self.document_norms[doc_id] = vector_norm(vector)

    def make_vector(self, frequencies):
        # TF logarithmic: 1 + ln(f), untuk f > 0.
        return {
            term: (1 + math.log(frequency)) * self.idf[term]
            for term, frequency in frequencies.items()
            if term in self.idf and frequency > 0
        }

    def score(self, query_tokens, candidates):
        query_vector = self.make_vector(Counter(query_tokens))
        query_norm = vector_norm(query_vector)
        if query_norm == 0:
            return {}

        scores = {}
        for doc_id in candidates:
            document_vector = self.document_vectors[doc_id]
            dot_product = sum(
                weight * document_vector.get(term, 0)
                for term, weight in query_vector.items()
            )
            denominator = query_norm * self.document_norms[doc_id]
            if denominator > 0 and dot_product > 0:
                scores[doc_id] = min(1.0, dot_product / denominator)
        return scores
