"""Inverted index: term -> {doc_id: frekuensi term di dokumen}."""

from collections import Counter


class InvertedIndex:
    def __init__(self, documents):
        self.postings = {}
        self.term_frequencies = {}
        self.lengths = {}

        for document in documents:
            doc_id = document["doc_id"]
            frequencies = Counter(document["tokens"])
            self.term_frequencies[doc_id] = frequencies
            self.lengths[doc_id] = len(document["tokens"])
            for term, frequency in frequencies.items():
                self.postings.setdefault(term, {})[doc_id] = frequency

        self.document_count = len(documents)
        self.average_length = (
            sum(self.lengths.values()) / self.document_count
            if self.document_count else 0
        )

    def document_frequency(self, term):
        """DF: jumlah dokumen yang mengandung term, bukan total kemunculannya."""
        return len(self.postings.get(term, {}))

    def candidates(self, terms, mode="OR"):
        """OR = gabungan postings; AND = irisan postings (Boolean retrieval)."""
        if mode not in {"OR", "AND"}:
            raise ValueError("Mode kandidat harus OR atau AND.")
        postings = [set(self.postings.get(term, {})) for term in set(terms)]
        if not postings:
            return set()
        if mode == "AND":
            return set.intersection(*postings)
        return set.union(*postings)
