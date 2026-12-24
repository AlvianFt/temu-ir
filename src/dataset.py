"""Baca CSV, validasi data, dan simpan hasil preprocessing yang bisa dipakai ulang."""

import csv
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlparse

from .indexing import InvertedIndex
from .preprocessing import normalize, preprocess


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA = BASE_DIR / "data" / "dataset_crawling_ir.csv"
PROCESSED_DATA = BASE_DIR / "data" / "dataset_preprocessed.csv"
METADATA = BASE_DIR / "index" / "metadata.json"
REQUIRED_FIELDS = {"doc_id", "title", "url", "content", "crawl_date"}


def dataset_signature():
    return hashlib.sha256(RAW_DATA.read_bytes()).hexdigest()


def pipeline_signature():
    """Perubahan aturan/dependensi memicu preprocessing ulang saat startup."""
    code = Path(__file__).read_bytes()
    code += Path(__file__).with_name("preprocessing.py").read_bytes()
    code += version("Sastrawi").encode()
    return hashlib.sha256(code).hexdigest()


def build_dataset():
    if not RAW_DATA.exists():
        raise FileNotFoundError(f"Dataset belum ditemukan: {RAW_DATA}")
    documents, discarded = [], []
    seen_ids, seen_urls, seen_contents = set(), set(), set()

    with RAW_DATA.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = REQUIRED_FIELDS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Kolom CSV tidak lengkap: {', '.join(sorted(missing))}")
        rows = list(reader)

    for line_number, row in enumerate(rows, start=2):
        row = {key: str(value or "").strip() for key, value in row.items() if key}
        reason = ""
        if any(not row.get(field) for field in REQUIRED_FIELDS):
            reason = "Field wajib kosong"
        elif row["doc_id"] in seen_ids:
            raise ValueError(f"doc_id berulang di baris {line_number}: {row['doc_id']}")
        else:
            url = urlparse(row["url"])
            if url.scheme not in {"http", "https"} or not url.netloc:
                reason = "URL tidak valid"
            elif row["url"] in seen_urls or normalize(row["content"]) in seen_contents:
                reason = "URL atau isi duplikat"

        if not reason:
            # Judul digabung sekali dengan isi; tidak ada pembobotan judul tambahan.
            tokens = preprocess(row["title"] + " " + row["content"])
            if not tokens:
                reason = "Tidak ada token setelah preprocessing"
        if reason:
            discarded.append({"line": line_number, "doc_id": row.get("doc_id"),
                              "reason": reason})
            continue

        seen_ids.add(row["doc_id"])
        seen_urls.add(row["url"])
        seen_contents.add(normalize(row["content"]))
        documents.append({**row, "tokens": tokens})

    if not documents:
        raise ValueError("Tidak ada dokumen valid yang bisa diindeks.")
    PROCESSED_DATA.parent.mkdir(exist_ok=True)
    METADATA.parent.mkdir(exist_ok=True)
    fields = ["doc_id", "title", "url", "content", "crawl_date", "source", "clean_text", "token_count"]
    with PROCESSED_DATA.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for document in documents:
            output = {field: document.get(field, "") for field in fields}
            output["clean_text"] = " ".join(document["tokens"])
            output["token_count"] = len(document["tokens"])
            writer.writerow(output)

    index = InvertedIndex(documents)
    (BASE_DIR / "index" / "inverted_index.json").write_text(
        json.dumps(index.postings, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    metadata = {
        "dataset_signature": dataset_signature(),
        "pipeline_signature": pipeline_signature(),
        "raw_count": len(rows), "document_count": len(documents),
        "vocabulary_size": len(index.postings),
        "average_length": index.average_length, "discarded": discarded,
    }
    METADATA.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return documents, metadata


def load_dataset():
    """Gunakan hasil tersimpan jika dataset dan aturan preprocessing belum berubah."""
    if PROCESSED_DATA.exists() and METADATA.exists():
        metadata = json.loads(METADATA.read_text(encoding="utf-8"))
        if (metadata["dataset_signature"] == dataset_signature()
                and metadata["pipeline_signature"] == pipeline_signature()):
            with PROCESSED_DATA.open(encoding="utf-8-sig", newline="") as file:
                documents = []
                for row in csv.DictReader(file):
                    row["tokens"] = row.pop("clean_text").split()
                    documents.append(row)
            return documents, metadata
    print("Menyiapkan dataset dan stemming. Tunggu sampai proses selesai...", flush=True)
    return build_dataset()
