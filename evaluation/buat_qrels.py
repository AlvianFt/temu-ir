"""Buat qrels.csv dari tinjauan_label.xlsx. Jalankan: python evaluation/buat_qrels.py

Kolom "label final" dipakai jika terisi; jika kosong, dipakai "usulan label".
Baris dengan peninjau "AI" tidak dihitung sebagai tinjauan manual.
Artikel di luar kandidat dianggap tidak relevan (0).
"""
import csv
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from src.dataset import RAW_DATA, dataset_signature  # noqa: E402


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main():
    sheet = load_workbook(HERE / "tinjauan_label.xlsx", read_only=True)["Tinjauan"]
    rows = sheet.iter_rows(values_only=True)
    header = next(rows)
    labels, reviewed, manual, changed = {}, 0, 0, 0
    for values in rows:
        row = dict(zip(header, values))
        if not row["topik"]:
            continue
        final = row["label final"]
        filled = final is not None and str(final).strip() != ""
        label = int(final if filled else row["usulan label"])
        if label not in (0, 1):
            raise ValueError(f"Label {row['topik']} {row['doc_id']} harus 0 atau 1.")
        labels[row["topik"], row["doc_id"]] = label
        reviewed += filled
        manual += filled and str(row.get("peninjau") or "").strip().upper() != "AI"
        changed += filled and label != int(row["usulan label"])

    doc_ids = [row["doc_id"] for row in read(RAW_DATA)]
    with (HERE / "qrels.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["query_id", "doc_id", "relevant"])
        for query in read(HERE / "queries.csv"):
            for doc_id in doc_ids:
                writer.writerow([query["query_id"], doc_id, labels.get((query["topic_id"], doc_id), 0)])
    metadata = {
        "dataset_signature": dataset_signature(), "judged_pairs": len(labels),
        "relevant_pairs": sum(labels.values()), "reviewed_pairs": reviewed,
        "manual_pairs": manual,
        "changed_pairs": changed,
        "status": ("Seluruh kandidat sudah ditinjau manual" if manual == len(labels) else
                   f"Label berbantuan AI; {manual} dari {len(labels)} pasangan sudah ditinjau manual"),
    }
    (HERE / "qrels_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(metadata["status"], "| relevan:", metadata["relevant_pairs"], "| diubah saat tinjauan:", changed)


if __name__ == "__main__":
    main()
