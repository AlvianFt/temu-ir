"""Jalankan: python evaluate.py. Hasil K=5 dan K=10 ditulis ke folder evaluation."""

import csv

from src.dataset import BASE_DIR, load_dataset
from src.evaluation import METRICS, evaluate
from src.search_engine import METHODS, SearchEngine


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    engine = SearchEngine(load_dataset()[0])
    details, summaries, runs = [], [], []
    for k in (5, 10):
        result = evaluate(engine, k)
        details += result["details"]
        summaries += result["summary"]
        if k == 10:
            runs = [{"query_id": query_id, "method": method, **{key: item[key] for key in
                     ("rank", "doc_id", "score", "relevant", "bm25_rank", "semantic_rank", "title")}}
                    for (query_id, method), items in result["runs"].items() for item in items]
        for row in result["summary"]:
            print(f"K={k:<3}{row['jenis']:<11}{METHODS[row['method']]:<17}"
                  + "  ".join(f"{m} {row[m]:.3f}" for m in METRICS))
    write_csv(BASE_DIR / "evaluation" / "results.csv", details)
    write_csv(BASE_DIR / "evaluation" / "summary.csv", summaries)
    write_csv(BASE_DIR / "evaluation" / "rankings_top10.csv", runs)
    print("Status label:", result["metadata"]["status"])
