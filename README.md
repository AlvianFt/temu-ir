# Temu

Mesin pencari untuk 300 berita pendidikan dari Suara.com. Satu query bisa dicari dengan empat metode, yaitu TF-IDF, BM25, Semantic Search, dan Hybrid Search, lalu hasilnya dibandingkan.

Coba langsung: https://temu-ir.streamlit.app/

Proyek ini dibuat untuk Tugas 3 mata kuliah Temu Kembali Informasi kelas C, Informatika Universitas Muhammadiyah Malang.

| Nama | NIM |
|---|---|
| Alvian Farhat | 202310370311436 |
| Alfito Afdhan Nugraha | 202310370311415 |

## Data

Artikel diambil dari halaman [tag pendidikan Suara.com](https://www.suara.com/tag/pendidikan) pada 14 Oktober 2026, saat mengerjakan Tugas 1. Isinya 300 artikel, tanpa URL atau isi yang berulang. Panjangnya 61 sampai 2.311 kata.

Data mentah ada di `data/dataset_crawling_ir.csv` dengan kolom berikut.

| Kolom | Isi |
|---|---|
| `doc_id` | Nomor artikel, D1 sampai D300 |
| `title` | Judul |
| `url` | Tautan artikel asli |
| `content` | Isi artikel |
| `crawl_date` | Waktu pengambilan |
| `source` | Sumber berita |

Hak cipta artikel tetap milik Suara.com. Data di sini hanya dipakai untuk tugas kuliah.

## Metode

| Metode | Cara kerja |
|---|---|
| TF-IDF + cosine | Memberi bobot pada kata, lalu membandingkan vektor query dan artikel |
| BM25 | Menghitung kecocokan kata dengan memperhatikan panjang artikel. k1 = 1,2 dan b = 0,75 |
| Semantic Search | Mengubah query dan artikel menjadi embedding, lalu mengurutkannya dengan cosine similarity |
| Hybrid Search | Menggabungkan peringkat BM25 dan Semantic Search dengan Reciprocal Rank Fusion, k = 60 |

TF-IDF dan BM25 berasal dari Tugas 2. Teksnya diubah ke huruf kecil, dibersihkan dari tanda baca dan kata umum, lalu diubah ke kata dasar dengan Sastrawi.

Semantic Search memakai model [`intfloat/multilingual-e5-small`](https://huggingface.co/intfloat/multilingual-e5-small). Model ini hanya membaca 512 token, sedangkan 224 artikel lebih panjang dari itu. Karena itu artikel dipecah per 180 kata dengan tumpang tindih 40 kata, dan skor artikel diambil dari bagian yang paling mirip dengan query.

## Hasil evaluasi

Pengujian memakai 20 query dari 10 topik. Setiap topik punya satu query kata kunci, misalnya "gaji guru", dan satu parafrase, misalnya "upah dan kesejahteraan pengajar sekolah". Semua metode diuji dengan query dan label relevansi yang sama.

Rata-rata pada 5 hasil teratas:

| Metode | Precision | Recall | MRR | MAP |
|---|---:|---:|---:|---:|
| TF-IDF + cosine | 0,720 | 0,376 | 0,938 | 0,764 |
| BM25 | 0,730 | 0,378 | **0,963** | 0,805 |
| Semantic Search | 0,720 | 0,362 | 0,910 | 0,766 |
| Hybrid Search | **0,750** | **0,392** | **0,963** | **0,815** |

MAP menurut jenis query:

| Metode | Kata kunci | Parafrase |
|---|---:|---:|
| TF-IDF + cosine | 0,846 | 0,683 |
| BM25 | 0,886 | **0,723** |
| Semantic Search | 0,896 | 0,635 |
| Hybrid Search | **0,926** | 0,704 |

Hybrid Search tertinggi secara keseluruhan, tetapi BM25 masih lebih baik pada query parafrase. Dengan 20 query, selisih sekecil ini belum cukup untuk menyebut satu metode selalu lebih unggul.

Kriteria relevansi tiap topik ada di [`evaluation/kriteria_relevansi.md`](evaluation/kriteria_relevansi.md). Hasil untuk K = 10 dan rincian per query ada di folder `evaluation`.

## Menjalankan di komputer sendiri

Yang dibutuhkan adalah Git dan Python 3.13. Internet diperlukan saat pertama kali dijalankan untuk mengunduh model sekitar 470 MB.

Unduh kode:

```bash
git clone https://github.com/AlvianFt/temu-ir.git
cd temu-ir
```

Pasang pustaka di Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Di Linux atau macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Jalankan aplikasi:

```bash
python app.py
```

Buka http://localhost:5000. Setelah model tersimpan di folder `models`, aplikasi bisa dipakai tanpa internet.

Versi Streamlit menampilkan halaman yang sama:

```bash
streamlit run streamlit_app.py
```

## Perintah lain

| Perintah | Kegunaan |
|---|---|
| `python evaluate.py` | Menghitung ulang evaluasi untuk K = 5 dan K = 10 |
| `python evaluation/buat_qrels.py` | Membuat ulang `qrels.csv` setelah kolom "label final" di `tinjauan_label.xlsx` diubah |
| `python -m unittest discover tests` | Menjalankan tes |

Penjelasan langkah demi langkah beserta keluarannya ada di [`Tugas_3_Semantic_Hybrid_Search.ipynb`](Tugas_3_Semantic_Hybrid_Search.ipynb).

## Isi folder

```text
app.py               aplikasi web Flask
streamlit_app.py     versi Streamlit
evaluate.py          menghitung metrik evaluasi
data/                dataset mentah dan hasil prapemrosesan
index/               inverted index dan embedding artikel
src/                 kode keempat metode, prapemrosesan, dan metrik
evaluation/          query, label, kriteria relevansi, dan hasil evaluasi
templates/, static/  tampilan web
tests/               tes program
```
