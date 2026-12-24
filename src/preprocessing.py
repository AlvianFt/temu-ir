"""Membersihkan teks dengan langkah yang sama untuk dokumen dan query."""

import html
import re
import unicodedata
from functools import lru_cache

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory


STEMMER = StemmerFactory().create_stemmer()
STOPWORDS = set(StopWordRemoverFactory().get_stop_words())
# Negasi dipertahankan karena mengubah makna. Nama media bukan topik berita.
STOPWORDS -= {"tidak", "bukan", "tak", "tanpa", "belum", "jangan"}
STOPWORDS |= {"suara", "com"}


def normalize(text):
    """Case folding, normalisasi Unicode, HTML, URL, dan spasi."""
    text = unicodedata.normalize("NFKC", html.unescape(str(text or ""))).lower()
    text = re.sub(r"<[^>]*>", " ", text)
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    return " ".join(text.split())


@lru_cache(maxsize=50000)
def stem_word(word):
    # Cache menyimpan hasil agar kata yang sama tidak di-stem berulang kali.
    return STEMMER.stem(word)


def preprocessing_steps(text):
    """Hasil setiap tahap ditampilkan pada halaman 'Pelajari index'."""
    normalized = normalize(text)
    # Huruf dan angka dipertahankan: MBG, PPPK, S1, dan 2026 tetap bisa dicari.
    tokens = re.findall(r"[a-z0-9]+", normalized)
    filtered = [word for word in tokens if word not in STOPWORDS]
    stemmed = [stem_word(word) for word in filtered]
    return {
        "normalized": normalized,
        "tokens": tokens,
        "filtered": filtered,
        "stemmed": [word for word in stemmed if word],
    }


def preprocess(text):
    return preprocessing_steps(text)["stemmed"]
