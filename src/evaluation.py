"""Metrik dan evaluasi keempat metode pada query, dokumen, dan label yang sama."""

import csv
import json
from collections import defaultdict
from statistics import mean

from .dataset import BASE_DIR, dataset_signature
from .search_engine import METHODS

METRICS = ("precision", "recall", "mrr", "map")


def retrieval_metrics(retrieved, relevant, k):
    """Semua metrik dihitung pada K teratas yang sama."""
    if not relevant:
        raise ValueError("Recall tidak terdefinisi jika query tidak punya dokumen relevan.")
    hits, reciprocal_rank, precision_sum = 0, 0.0, 0.0
    for rank, doc_id in enumerate(retrieved[:k], start=1):
        if doc_id in relevant:
            hits += 1
            reciprocal_rank = reciprocal_rank or 1 / rank
            precision_sum += hits / rank
    return {"hits": hits, "precision": hits / k, "recall": hits / len(relevant),
            "mrr": reciprocal_rank, "map": precision_sum / min(k, len(relevant))}


def load_ground_truth(doc_ids):
    directory = BASE_DIR / "evaluation"
    metadata = json.loads((directory / "qrels_metadata.json").read_text(encoding="utf-8"))
    if metadata["dataset_signature"] != dataset_signature():
        raise ValueError("Dataset berubah, sehingga label di evaluation/qrels.csv tidak lagi cocok.")
    with (directory / "queries.csv").open(encoding="utf-8-sig", newline="") as file:
        queries = list(csv.DictReader(file))
    labels = defaultdict(dict)
    with (directory / "qrels.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            labels[row["query_id"]][row["doc_id"]] = int(row["relevant"])
    for query in queries:
        if set(labels[query["query_id"]]) != set(doc_ids):
            raise ValueError(f"Label {query['query_id']} belum lengkap.")
    relevant = {query_id: {doc_id for doc_id, label in rows.items() if label}
                for query_id, rows in labels.items()}
    return queries, relevant, metadata


def average(rows):
    return {metric: mean(row[metric] for row in rows) for metric in METRICS}


def evaluate(engine, k=5):
    queries, relevant, metadata = load_ground_truth(engine.documents)
    details, runs = [], {}
    for query in queries:
        query_id = query["query_id"]
        for method in METHODS:
            results = engine.search(query["query"], method, k)["results"]
            for item in results:
                item["relevant"] = int(item["doc_id"] in relevant[query_id])
            runs[query_id, method] = results
            details.append({**query, "method": method, "k": k,
                            "relevant_count": len(relevant[query_id]),
                            **retrieval_metrics([r["doc_id"] for r in results],
                                                relevant[query_id], k),
                            "retrieved_ids": " ".join(r["doc_id"] for r in results)})
    summary = []
    for kind in ("semua", "kata_kunci", "parafrase"):
        for method in METHODS:
            rows = [r for r in details if r["method"] == method and kind in ("semua", r["jenis"])]
            summary.append({"jenis": kind, "method": method, "k": k,
                            "jumlah_query": len(rows), **average(rows)})
    return {"queries": queries, "relevant": relevant, "metadata": metadata,
            "details": details, "runs": runs, "summary": summary, "k": k}
