"""Antarmuka Streamlit untuk versi online. Jalankan: streamlit run streamlit_app.py

Mesin pencarian dan evaluasinya sama dengan versi Flask (app.py), diambil dari folder src.
"""

from html import escape
from time import perf_counter

import streamlit as st

from src.dataset import load_dataset
from src.evaluation import evaluate
from src.hybrid import RRF_DEPTH, RRF_K
from src.pembahasan import CAUSES
from src.search_engine import METHODS, SearchEngine
from src.semantic import CHUNK_OVERLAP, CHUNK_WORDS, MODEL_NAME

SCORES = {"tfidf": "Cosine", "bm25": "BM25", "semantic": "Cosine", "hybrid": "RRF"}
CHOICES = {"tfidf": "TF-IDF", "bm25": "BM25", "semantic": "Semantic", "hybrid": "Hybrid",
           "compare": "Bandingkan"}
KINDS = {"semua": "Semua query", "kata_kunci": "Kata kunci", "parafrase": "Parafrase"}
METRICS = {"map": "MAP", "precision": "Precision", "recall": "Recall", "mrr": "MRR"}
EXAMPLES = ("gaji guru", "sekolah rakyat", "belajar di sekolah non-negeri tanpa membayar SPP")

STYLE = """<style>
.m-tfidf{--c:#1a86d9;--d:#1164a6}.m-bm25{--c:#3fa32a;--d:#2a7819}
.m-semantic{--c:#a24bd8;--d:#7a2cab}.m-hybrid{--c:#ee7711;--d:#b04c00}
.t-head{font-size:22px;font-weight:800;color:var(--d);margin:4px 0 12px}
.t-card{background:#fff;border:2px solid #d5cfdb;border-radius:16px;padding:14px 18px;margin-bottom:12px}
.t-meta{display:flex;flex-wrap:wrap;gap:10px;font-size:14px;color:#6c6377}
.t-meta b{color:var(--d)}.t-meta .s{margin-left:auto;font-variant-numeric:tabular-nums}
.t-card a{display:block;margin:6px 0;font-size:18px;font-weight:800;line-height:1.3;color:#433a4d}
.t-card p{margin:0;color:#6c6377;line-height:1.55;overflow-wrap:anywhere}
.t-bar{display:grid;grid-template-columns:140px 1fr 52px;gap:12px;align-items:center;margin:12px 0;font-weight:700}
.t-bar i{display:block;height:20px;width:calc(var(--v)*100%);background:var(--c);border-radius:0 4px 4px 0}
.t-hit{display:flex;gap:8px;padding:8px 0;border-top:1px solid #e6e2ea;line-height:1.4}
.t-hit a{color:#433a4d}.t-hit b{flex:none;width:18px;color:#23782a}
</style>"""


@st.cache_resource(show_spinner="Menyiapkan mesin pencarian. Pertama kali bisa beberapa menit...")
def get_engine():
    documents, metadata = load_dataset()
    return SearchEngine(documents), metadata


@st.cache_resource(show_spinner="Menghitung evaluasi...")
def get_report(k):
    return evaluate(get_engine()[0], k)


def number(value, digits=3):
    return f"{value:.{digits}f}".replace(".", ",")


def link(item):
    return (f'<a href="{escape(item["url"])}" target="_blank" rel="noopener noreferrer">'
            f'{escape(item["title"])}</a>')


def show_results(name, search):
    cards = [f'<div class="t-head">{METHODS[name]}</div>']
    for item in search["results"]:
        why = "<strong>Kalimat paling mirip:</strong> " if name in ("semantic", "hybrid") else ""
        ranks = ""
        if name == "hybrid":
            bm25 = f'#{item["bm25_rank"]}' if item["bm25_rank"] else "tidak ada"
            ranks = f'<span>BM25: {bm25}</span><span>Semantic: #{item["semantic_rank"]}</span>'
        cards.append(
            f'<div class="t-card"><div class="t-meta"><b>#{item["rank"]}</b><span>{escape(item["doc_id"])}</span>'
            f'{ranks}<span class="s">{SCORES[name]} {number(item["score"], 4)}</span></div>'
            f'{link(item)}<p>{why}{escape(item["snippet"])}</p></div>')
    if not search["results"]:
        cards.append('<div class="t-card"><p>Tidak ada artikel yang memuat kata dari query ini. '
                     'Coba Semantic Search atau kata lain.</p></div>')
    st.html(f'<div class="m-{name}">{"".join(cards)}</div>')


def use_example(text):
    st.session_state.query = text


def search_page():
    engine, metadata = get_engine()
    st.title("Cari berita pendidikan")
    st.write("Tulis kata kunci atau kalimat biasa, lalu lihat cara tiap metode menemukannya.")
    with st.form("cari"):
        query = st.text_input("Topik, kata kunci, atau kalimat", key="query",
                              placeholder="Contoh: gaji guru", max_chars=300)
        method = st.segmented_control("Metode", list(CHOICES), default="hybrid", key="method",
                                      format_func=CHOICES.get, required=True)
        top_k = st.segmented_control("Jumlah hasil", [5, 10], default=5, key="top_k",
                                     format_func=lambda n: f"Top {n}", required=True)
        st.form_submit_button("Cari", type="primary", icon=":material/search:")

    query = query.strip()
    if not query:
        st.caption(f"Belum ada ide? Coba salah satu contoh ini. Koleksinya {metadata['document_count']} "
                   "berita pendidikan dari Suara.com.")
        with st.container(horizontal=True):
            for text in EXAMPLES:
                st.button(text, on_click=use_example, args=(text,))
        return

    start = perf_counter()
    names = list(METHODS) if method == "compare" else [method]
    searches = {name: engine.search(query, name, top_k, excerpts=True) for name in names}
    st.caption(f"Selesai dalam {(perf_counter() - start) * 1000:.0f} milidetik")
    if method == "compare":
        st.info("Bandingkan urutan artikelnya, bukan angkanya, karena skala skornya berbeda.")
        for pair in (names[:2], names[2:]):
            for column, name in zip(st.columns(2), pair):
                with column:
                    show_results(name, searches[name])
    else:
        show_results(method, searches[method])

    first = searches[names[0]]
    with st.expander("Bagaimana query ini diproses"):
        st.text("TF-IDF dan BM25 memakai kata dasar: "
                + (", ".join(first["tokens"]) or "tidak ada kata tersisa"))
        if first["unknown_terms"]:
            st.text("Tidak ada dalam koleksi: " + ", ".join(first["unknown_terms"]))
        st.text("Semantic Search memakai kalimat asli dan selalu mengurutkan semua artikel, "
                "jadi hasilnya tetap muncul walaupun tidak ada yang relevan.")


def how_page():
    engine, metadata = get_engine()
    st.title("Perjalanan sebuah query")
    st.write("BM25 mencari kata yang sama. Semantic Search mencari kalimat yang vektornya berdekatan. "
             "Hybrid menggabungkan urutan keduanya.")
    st.markdown(f"""
1. **Kumpulkan artikel.** {metadata['document_count']} artikel dari Tugas 1, judul dan isi.
2. **Buat index kata.** Teks dirapikan dan diubah ke kata dasar untuk TF-IDF dan BM25.
3. **Pecah artikel.** Isi dibagi per {CHUNK_WORDS} kata, tumpang tindih {CHUNK_OVERLAP} kata, supaya muat di model.
4. **Ubah jadi vektor.** {len(engine.semantic.chunks)} bagian diubah menjadi vektor 384 dimensi.
5. **Hitung kemiripan.** Skor cosine artikel diambil dari bagian yang paling mirip dengan query.
6. **Gabungkan peringkat.** Peringkat BM25 dan Semantic digabung dengan RRF.
""")

    st.header("Coba hitung peringkatnya")
    query = st.text_input("Query", "bangunan kelas tidak layak dipakai belajar", max_chars=300).strip()
    st.code(f"Skor = 1 / ({RRF_K} + peringkat BM25) + 1 / ({RRF_K} + peringkat Semantic)", language=None)

    def part(rank):
        if not rank:
            return "tidak ditemukan"
        return f"#{rank}, tidak dihitung" if rank > RRF_DEPTH else f"#{rank}: 1/{RRF_K + rank}"

    results = engine.search(query, "hybrid", 5)["results"] if query else []
    if results:
        st.dataframe([{"Peringkat": r["rank"], "Artikel": r["title"], "BM25": part(r["bm25_rank"]),
                       "Semantic": part(r["semantic_rank"]), "Skor": number(r["score"], 4)}
                      for r in results], hide_index=True)
    st.caption(f"Hanya {RRF_DEPTH} artikel teratas dari tiap metode yang dihitung. Kemiripan vektor bukan "
               "berarti sistem memahami makna seperti manusia, jadi hasilnya tetap bisa keliru.")

    st.header("Pembersihan data")
    st.markdown(f"""
- Artikel dibuang jika kolom wajibnya kosong, URL-nya tidak valid, atau URL maupun isinya sama dengan artikel lain.
- Dari {metadata['raw_count']} artikel, {len(metadata['discarded'])} dibuang dan {metadata['document_count']} dipakai.
- Untuk TF-IDF dan BM25, teks dibuat huruf kecil, dibersihkan dari HTML dan tautan, dibuang kata umumnya, lalu diubah ke kata dasar.
- Untuk Semantic Search, hanya tautan yang dibuang karena model membaca konteks antarkata.
""")
    st.header("Kenapa memakai model ini")
    st.markdown(f"""
[{MODEL_NAME}](https://huggingface.co/{MODEL_NAME})
- **Mendukung bahasa Indonesia.** Pada uji Mr. TyDi berbahasa Indonesia, pembuat model melaporkan MRR@10 63,2, sedangkan BM25 38,2.
- **Dilatih untuk pencarian.** Model membedakan query dan isi dokumen.
- **Ringan dan terbuka.** Sekitar 118 juta parameter dan 470 MB, dengan lisensi MIT.
- **Batasannya:** hanya membaca 512 token, dan model lain belum dibandingkan di proyek ini.
""")


def evaluation_page():
    st.title("Rapor keempat metode")
    st.write("Semua metode diuji pada artikel, query, dan label relevansi yang sama.")
    with st.container(horizontal=True):
        metric = st.segmented_control("Ukuran", list(METRICS), default="map",
                                      format_func=METRICS.get, required=True)
        kind = st.segmented_control("Jenis query", list(KINDS), default="semua",
                                    format_func=KINDS.get, required=True)
        k = st.segmented_control("Jumlah hasil", [5, 10], default=5, key="eval_k",
                                 format_func=lambda n: f"Top {n}", required=True)
    try:
        report = get_report(k)
    except (ValueError, FileNotFoundError) as error:
        st.error(f"Evaluasi belum dapat dihitung. {error}")
        return
    st.info(f"Status label: {report['metadata']['status']}.")

    st.header(f"{METRICS[metric]}@{k}, {KINDS[kind].lower()}")
    rows = [row for row in report["summary"] if row["jenis"] == kind]
    st.html("".join(f'<div class="t-bar m-{r["method"]}"><span>{METHODS[r["method"]]}</span>'
                    f'<span><i style="--v:{r[metric]:.3f}"></i></span><span>{number(r[metric])}</span></div>'
                    for r in rows))
    st.dataframe([{"Metode": METHODS[r["method"]], **{f"{label}@{k}": number(r[key])
                                                       for key, label in METRICS.items()}}
                  for r in rows], hide_index=True)
    st.caption(f"Dengan {len(report['queries'])} query, selisih kecil belum membuktikan satu metode "
               "lebih unggul secara umum.")

    st.header("Rincian per query")
    queries = {q["query_id"]: q["query"] for q in report["queries"]}
    query_id = st.selectbox("Pilih query", list(queries), index=list(queries).index("Q04"),
                            format_func=lambda i: f"{i}: {queries[i]}")
    st.caption(f"{len(report['relevant'][query_id])} artikel relevan dalam koleksi. "
               "Tanda ✓ berarti artikel itu relevan.")
    names = list(METHODS)
    for pair in (names[:2], names[2:]):
        for column, name in zip(st.columns(2), pair):
            run = report["runs"][query_id, name]
            hits = "".join(f'<div class="t-hit"><b>{"✓" if r["relevant"] else "–"}</b>'
                           f'<span>{r["rank"]}. {link(r)}</span></div>' for r in run)
            column.html(f'<div class="m-{name}"><div class="t-head">{METHODS[name]}: '
                        f'{sum(r["relevant"] for r in run)} dari {k}</div>{hits}</div>')
    if query_id in CAUSES:
        st.subheader("Kemungkinan penyebab perbedaannya")
        st.markdown("\n".join(f"- {text}" for text in CAUSES[query_id]))
        st.caption("Berlaku untuk lima hasil teratas. Buktinya dihitung di notebook bagian 9.")
    else:
        st.caption(f"Penjelasan penyebab ditulis untuk {', '.join(CAUSES)}, yang hasilnya paling berbeda.")

    st.header("Artikel relevan yang ditemukan per query")
    hits = {(r["query_id"], r["method"]): r["hits"] for r in report["details"]}
    st.dataframe([{"Query": f"{i}: {text}", "Relevan": len(report["relevant"][i]),
                   **{METHODS[name]: hits[i, name] for name in METHODS}}
                  for i, text in queries.items()], hide_index=True)


st.set_page_config(page_title="Temu: Pencarian Berita Pendidikan", page_icon="static/media/logo.svg")
st.logo("static/media/logo.svg", size="large")
st.html(STYLE)
st.navigation([st.Page(search_page, title="Cari", icon=":material/search:", default=True),
               st.Page(how_page, title="Cara Kerja", icon=":material/route:", url_path="cara-kerja"),
               st.Page(evaluation_page, title="Evaluasi", icon=":material/bar_chart:", url_path="evaluasi")],
              position="top").run()
