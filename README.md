# Temu: Semantic dan Hybrid Search (Tugas 3)

Pencarian 300 berita pendidikan Suara.com dengan empat metode: TF-IDF + Cosine dan BM25 dari
Tugas 2, Semantic Search, dan Hybrid Search.

## Menjalankan

```powershell
.\.venv\Scripts\python.exe app.py
```

Buka http://localhost:5000. Halamannya: Pencarian, Cara Kerja, dan Evaluasi.

Untuk menyiapkan di komputer lain:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Model (sekitar 470 MB) diunduh ke folder `models` saat pertama dijalankan. Setelah itu aplikasi bisa
dipakai tanpa internet.

## Versi Streamlit

`streamlit_app.py` menampilkan halaman Flask yang sama persis di Streamlit, untuk versi online. Perubahan di
`templates/` dan `static/` otomatis ikut.

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Di https://share.streamlit.io: **Create app**, repository `AlvianFt/temu-ir`, branch `main`, main file
`streamlit_app.py`, lalu pilih Python 3.13 di **Advanced settings**.

## Label relevansi

Label final diisi AI dan belum ditinjau manual. Untuk meninjaunya sendiri:

1. Di `evaluation/tinjauan_label.xlsx`, ubah **label final** (0 atau 1) bila perlu, lalu ganti "AI" di kolom
   **peninjau** dengan namamu.
2. Jalankan perintah berikut, lalu buka ulang aplikasi dan jalankan ulang notebook.

```powershell
.\.venv\Scripts\python.exe evaluation/buat_qrels.py
.\.venv\Scripts\python.exe evaluate.py
```

Baris yang label finalnya kosong memakai usulan label. Status peninjauan tampil di halaman Evaluasi.

## Parameter

| Bagian | Nilai |
|---|---|
| Model | `intfloat/multilingual-e5-small`, 384 dimensi, batas 512 token, revisi dikunci di `src/semantic.py` |
| Sumber model | https://huggingface.co/intfloat/multilingual-e5-small, lisensi MIT. Alasan pemilihan ada di notebook bagian 3 dan halaman Cara Kerja |
| Pemecahan artikel | 180 kata, tumpang tindih 40 kata, judul disertakan di tiap bagian (976 bagian) |
| Skor Semantic | cosine tertinggi di antara bagian artikel |
| BM25 | k1 = 1,2; b = 0,75 |
| Hybrid | Reciprocal Rank Fusion, k = 60, 50 artikel teratas dari BM25 dan Semantic |
| Evaluasi | 20 query, K = 5 dan 10, Precision, Recall, MRR, MAP |

Parameter ditetapkan sebelum evaluasi dan tidak disetel dari query uji.

## Isi folder

| Berkas | Isi |
|---|---|
| `Tugas_3_Semantic_Hybrid_Search.ipynb` | Notebook lengkap beserta keluarannya |
| `app.py`, `templates/`, `static/` | Prototipe web: Cari, Cara Kerja, Evaluasi |
| `streamlit_app.py`, `static/index.html` | Versi Streamlit dan penghubungnya ke halaman Flask |
| `static/koran.js` | Lembar koran di latar beranda dan rak hasil, satu lembar untuk tiap artikel |
| `src/semantic.py`, `src/hybrid.py` | Semantic Search dan RRF |
| `src/pembahasan.py` | Penjelasan penyebab perbedaan hasil di halaman Evaluasi |
| `evaluation/kriteria_relevansi.md` | Kriteria relevansi per topik |
| `evaluation/tinjauan_label.xlsx` | Lembar peninjauan 509 pasangan topik dan artikel |
| `evaluation/summary.csv`, `results.csv`, `rankings_top10.csv` | Hasil evaluasi |
| `tests/` | `python -m unittest discover tests` |
