"""Kumpulkan kandidat penilaian per topik: Top-20 keempat metode, label lama, dan istilah topik.

Jalankan: python evaluation/kumpulkan_kandidat.py keluaran.json
Label lama dibaca dari folder Tugas 2 dan tidak diubah. Keluaran tidak memuat metode atau peringkat asal.
"""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TUGAS2 = HERE.parents[1] / "Tugas 2"
sys.path.insert(0, str(HERE.parent))
from src.dataset import load_dataset  # noqa: E402
from src.search_engine import METHODS, SearchEngine  # noqa: E402

DEPTH = 20
# Semua pola dalam satu topik harus muncul minimal sekian kali pada judul + isi.
SWEEP = {
    "T01": (2, [r"sekolah rakyat"]),
    "T02": (2, [r"\bmbg\b|makan bergizi", r"(anggaran|dana|pos) pendidikan"]),
    "T03": (1, [r"gibran", r"ijazah|syarat pendidikan|lulus"]),
    "T04": (2, [r"\bguru", r"\bgaji|\bupah|tunjangan|honor|sejahtera"]),
    "T05": (1, [r"keracunan"]),
    "T06": (1, [r"(sekolah|pendidikan)[^.]{0,60}swasta", r"gratis"]),
    "T07": (1, [r"\bai\b|kecerdasan (buatan|artifisial)", r"batas|aturan|atur|larang"]),
    "T08": (2, [r"beasiswa|kip kuliah|\bkjmu\b|\bkjp\b|\bpip\b"]),
    "T09": (1, [r"(sekolah|kelas|gedung|sdn|madrasah)[^.]{0,80}(rusak|ambruk|roboh|direvitalisasi|revitalisasi|renovasi|tidak layak|tak layak|darurat)"]),
    "T10": (1, [r"hardiknas|hari pendidikan nasional"]),
}

# Tambahan dari pembacaan semua judul dan pencarian istilah padanan.
EXTRA = {
    "T02": ["D87", "D185"], "T04": ["D141", "D183"], "T08": ["D122", "D191"],
    "T09": ["D52", "D226", "D260"], "T10": ["D242"],
}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main(output):
    documents, _ = load_dataset()
    engine = SearchEngine(documents)
    queries = read(HERE / "queries.csv")
    topic_of = {q["query_id"]: q["topic_id"] for q in queries}
    pool = {topic: set() for topic in topic_of.values()}
    for q in queries:
        for method in METHODS:
            pool[q["topic_id"]] |= {r["doc_id"] for r in
                                    engine.search(q["query"], method, DEPTH)["results"]}
    for row in read(TUGAS2 / "evaluation" / "qrels.csv"):
        if row["relevant"] == "1":
            pool[topic_of[row["query_id"]]].add(row["doc_id"])
    for topic, (minimum, patterns) in SWEEP.items():
        for d in documents:
            text = (d["title"] + ". " + d["content"]).lower()
            if all(len(re.findall(p, text)) >= minimum for p in patterns):
                pool[topic].add(d["doc_id"])
    for topic, ids in EXTRA.items():
        pool[topic].update(ids)
    result = {t: sorted(ids, key=lambda i: int(i[1:])) for t, ids in pool.items()}
    Path(output).write_text(json.dumps(result), encoding="utf-8")
    print({t: len(ids) for t, ids in result.items()}, "total", sum(map(len, result.values())),
          "artikel unik", len(set().union(*pool.values())))


if __name__ == "__main__":
    main(sys.argv[1])
