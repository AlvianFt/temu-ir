"""Antarmuka Flask. Jalankan dari folder proyek: python app.py"""

from collections import Counter
from functools import lru_cache
from time import perf_counter

from flask import Flask, render_template, request

from src.dataset import load_dataset
from src.evaluation import evaluate
from src.hybrid import RRF_DEPTH, RRF_K
from src.pembahasan import CAUSES
from src.preprocessing import preprocess
from src.search_engine import METHODS, SearchEngine
from src.semantic import CHUNK_OVERLAP, CHUNK_WORDS, MODEL_NAME

EXAMPLE_WORDS = ("sekolah", "guru", "rakyat", "beasiswa", "gaji")
SCORES = {"tfidf": "Cosine", "bm25": "BM25", "semantic": "Cosine", "hybrid": "RRF"}


def article_count(index, word):
    return len(index.postings.get(preprocess(word)[0], ()))


def create_app(engine=None):
    app = Flask(__name__)
    documents, metadata = load_dataset()
    engine = engine or SearchEngine(documents)
    cached_evaluation = lru_cache(maxsize=2)(lambda k: evaluate(engine, k))

    # Bahan contoh di beranda, diambil dari index dan hasil pencarian asli.
    idf = [{"word": word, "count": article_count(engine.index, word),
            "idf": engine.tfidf.idf.get(preprocess(word)[0], 0)} for word in EXAMPLE_WORDS]
    demo = {"idf": idf, "idf_max": max(row["idf"] for row in idf) or 1,
            "school_count": article_count(engine.index, "sekolah"),
            "sample": engine.search("gaji guru", "hybrid", 5)["results"],
            # Judul dipakai koran.js: satu lembar koran untuk tiap artikel.
            "articles": [[d["doc_id"], d["title"]] for d in documents]}

    def top_k():
        return 10 if request.args.get("k") == "10" else 5

    @app.context_processor
    def shared_data():
        return {"stats": {**metadata, "chunk_count": len(engine.semantic.chunks)},
                "methods": METHODS, "score_names": SCORES,
                "config": {"model": MODEL_NAME, "chunk": CHUNK_WORDS, "overlap": CHUNK_OVERLAP,
                           "rrf_k": RRF_K, "rrf_depth": RRF_DEPTH,
                           "k1": engine.bm25.k1, "b": engine.bm25.b}}

    @app.get("/")
    def home():
        query = request.args.get("q", "").strip()[:300]
        method = request.args.get("method", "hybrid")
        method = method if method in METHODS or method == "compare" else "hybrid"
        start = perf_counter()
        names = METHODS if method == "compare" else [method]
        searches = {name: engine.search(query, name, top_k(), excerpts=True) for name in names} if query else {}
        return render_template("home.html", page="search", query=query, method=method,
                               top_k=top_k(), searches=searches,
                               first=next(iter(searches.values()), None),
                               shared=Counter(item["doc_id"] for search in searches.values()
                                              for item in search["results"]),
                               elapsed=(perf_counter() - start) * 1000, **demo)

    @app.get("/cara-kerja")
    def how_it_works():
        query = request.args.get("q", "").strip()[:300] or "bangunan kelas tidak layak dipakai belajar"
        return render_template("how.html", page="how", query=query,
                               result=engine.search(query, "hybrid", 5))

    @app.get("/evaluasi")
    def evaluation():
        try:
            report = cached_evaluation(top_k())
        except (ValueError, FileNotFoundError) as error:
            return render_template("evaluation.html", page="evaluation", error=str(error)), 409
        by_id = {q["query_id"]: q for q in report["queries"]}
        selected = by_id.get(request.args.get("query_id"), by_id.get("Q04", report["queries"][0]))
        table = {}
        for row in report["details"]:
            table.setdefault(row["query_id"], {})[row["method"]] = row
        return render_template("evaluation.html", page="evaluation", report=report,
                               table=table, selected=selected, causes=CAUSES)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
