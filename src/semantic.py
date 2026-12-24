"""Semantic Search: embedding Sentence Transformers + cosine similarity.

Artikel dipecah menjadi beberapa bagian karena model hanya membaca 512 token.
Skor artikel adalah cosine tertinggi di antara bagian-bagiannya.
"""

import hashlib
import json
import os
import re
from importlib.metadata import version

import numpy as np

from .dataset import BASE_DIR

MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
MODEL_DIR = BASE_DIR / "models"
EMBEDDINGS = BASE_DIR / "index" / "embeddings.npz"
CHUNK_WORDS = 180
CHUNK_OVERLAP = 40
# Awalan ini diwajibkan oleh model E5.
QUERY_PREFIX = "query: "
PASSAGE_PREFIX = "passage: "


def split_chunks(content, size=CHUNK_WORDS, overlap=CHUNK_OVERLAP):
    """Potong isi per `size` kata; bagian bersebelahan berbagi `overlap` kata."""
    if not 0 <= overlap < size:
        raise ValueError("Overlap harus >= 0 dan lebih kecil dari ukuran bagian.")
    # Tautan tidak bermakna dan bisa membuat bagian melebihi batas 512 token.
    words = re.sub(r"https?://\S+|www\.\S+", " ", content).split()
    chunks, start = [], 0
    while True:
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            return chunks
        start += size - overlap


def split_sentences(chunk):
    """Pecah bagian artikel menjadi kalimat utuh.

    Bagian dipotong per jumlah kata, jadi awal dan akhirnya bisa berupa potongan kalimat.
    Potongan itu dibuang selama masih ada kalimat lain.
    """
    text = re.sub(r"\bSuara\.com\s*-\s*", "", " ".join(chunk.split()))
    text = re.sub(r"(?<=[.!?])\s+\.(?=\s)", "", text)  # titik ganda sisa crawling
    parts = re.split(r"(?<=[.!?])\s+(?=[\"“'(]?[A-Z0-9])|(?<=[.!?][\"”])\s+(?=[\"“'(]?[A-Z0-9])", text)
    parts = [part.strip() for part in parts if part.strip()]
    if len(parts) > 1 and not re.match(r"[\"“'(]?[A-Z0-9]", parts[0]):
        parts = parts[1:]
    if len(parts) > 1 and not re.search(r"[.!?][\"”)]?$", parts[-1]):
        parts = parts[:-1]
    # Pecahan sangat pendek, misalnya setelah singkatan "No.", digabung ke kalimat sebelumnya.
    sentences = []
    for part in parts:
        if sentences and (len(part.split()) < 4 or len(sentences[-1].split()) < 4):
            sentences[-1] += " " + part
        else:
            sentences.append(part)
    return sentences


def load_model():
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    from sentence_transformers import SentenceTransformer

    options = {"cache_folder": str(MODEL_DIR), "revision": MODEL_REVISION}
    try:  # Pakai model yang sudah tersimpan agar aplikasi bisa berjalan tanpa internet.
        return SentenceTransformer(MODEL_NAME, local_files_only=True, **options)
    except OSError:
        print(f"Mengunduh model {MODEL_NAME} (sekali saja)...", flush=True)
        return SentenceTransformer(MODEL_NAME, **options)


class SemanticRetrieval:
    def __init__(self, documents, model=None, cache=EMBEDDINGS):
        self.model = model or load_model()
        self.chunk_docs, self.chunks = [], []
        for document in documents:
            for chunk in split_chunks(document["content"]):
                self.chunk_docs.append(document["doc_id"])
                self.chunks.append(chunk)
        # Judul disertakan pada setiap bagian supaya konteks artikelnya tidak hilang.
        titles = {d["doc_id"]: d["title"] for d in documents}
        self.passages = [f"{PASSAGE_PREFIX}{titles[i]}. {chunk}"
                         for i, chunk in zip(self.chunk_docs, self.chunks)]
        self.embeddings = self._load_or_encode(cache)
        self._sentences = {}  # bagian artikel -> (kalimat, vektornya), diisi saat dibutuhkan

    def _signature(self):
        parts = [MODEL_NAME, MODEL_REVISION, version("sentence-transformers"), *self.passages]
        return hashlib.sha256(json.dumps(parts).encode()).hexdigest()

    def _load_or_encode(self, cache):
        signature = self._signature()
        if cache and cache.exists():
            with np.load(cache) as saved:
                if str(saved["signature"]) == signature:
                    return saved["embeddings"]
        print(f"Membuat embedding {len(self.passages)} bagian artikel...", flush=True)
        embeddings = self._encode(self.passages)
        if cache:
            cache.parent.mkdir(exist_ok=True)
            np.savez_compressed(cache, embeddings=embeddings, signature=signature)
        return embeddings

    def _encode(self, texts):
        # Vektor dinormalisasi, sehingga dot product sama dengan cosine similarity.
        return self.model.encode(texts, normalize_embeddings=True, batch_size=32,
                                 convert_to_numpy=True, show_progress_bar=False)

    def score(self, query):
        """Kembalikan {doc_id: (cosine, bagian terbaik)} untuk semua artikel."""
        if not query.strip():
            return {}
        similarity = self.embeddings @ self._encode([QUERY_PREFIX + query])[0]
        best = {}
        for position, value in enumerate(similarity):
            doc_id = self.chunk_docs[position]
            if doc_id not in best or value > best[doc_id][0]:
                best[doc_id] = (float(value), self.chunks[position])
        return best

    def excerpts(self, query, chunks, width=300):
        """Kutipan dari tiap bagian, dimulai dari kalimat yang cosine-nya tertinggi terhadap query.

        Hanya untuk tampilan. Skor dan urutan artikel tidak berubah.
        """
        missing = [chunk for chunk in dict.fromkeys(chunks) if chunk not in self._sentences]
        if missing:
            sentences = [split_sentences(chunk) for chunk in missing]
            vectors = self._encode([PASSAGE_PREFIX + s for group in sentences for s in group])
            start = 0
            for chunk, group in zip(missing, sentences):
                self._sentences[chunk] = (group, vectors[start:start + len(group)])
                start += len(group)
        vector = self._encode([QUERY_PREFIX + query])[0]
        excerpts = []
        for chunk in chunks:
            sentences, vectors = self._sentences[chunk]
            position = int(np.argmax(vectors @ vector))
            text = sentences[position]
            for sentence in sentences[position + 1:]:  # tambah konteks selama masih muat
                if len(text) + len(sentence) + 1 > width:
                    break
                text += " " + sentence
            excerpts.append(text)
        return excerpts
