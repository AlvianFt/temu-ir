"""Kemungkinan penyebab perbedaan hasil, ditampilkan di halaman Evaluasi.

Bukti angkanya dihitung di notebook bagian 9. Penjelasan ini berlaku untuk lima hasil teratas.
"""

CAUSES = {
    "Q04": [
        "BM25 menghitung kemunculan kata, bukan pokok beritanya. Artikel tentang proyek LNG Blok Masela "
        "naik ke peringkat 5 karena memuat kata “gaji” 5 kali, padahal gaji guru hanya contoh.",
        "Artikel FPTHSI yang membahas gaji guru hanya memuat kata itu 2 kali, jadi BM25 menaruhnya di "
        "peringkat 7. Semantic Search menaruhnya di peringkat 5.",
    ],
    "Q16": [
        "Query tidak memuat kata “swasta” atau “gratis”, dan artikel 103 sekolah swasta gratis tidak "
        "memuat “non”, “bayar”, atau “SPP”. BM25 menaruhnya di peringkat 22, Semantic Search di peringkat 1.",
        "Kata “non” malah cocok dengan “non-ASN” pada dua artikel tentang guru, sehingga BM25 menaikkannya.",
        "Semantic Search juga belum tepat: skor 10 hasil teratasnya hanya berselisih 0,013, "
        "sehingga artikel ijazah Gibran ikut masuk.",
    ],
    "Q18": [
        "Semantic Search menangkap topik umum “biaya pendidikan”, jadi yang naik adalah berita kenaikan biaya "
        "sekolah, bukan bantuannya. Saat kata “biaya” dihapus dari query, artikel relevannya naik dari 1 menjadi 4.",
        "BM25 terbantu kata “bantuan” dan “mahasiswa”. Artikel KJMU memuat “mahasiswa” 8 kali dan ada di "
        "peringkat 5, sedangkan di Semantic Search peringkat 62.",
    ],
    "Q19": [
        "Frasa “tidak layak” kemungkinan menarik vektor query ke berita Gibran yang membahas “tidak memenuhi "
        "syarat”. Saat frasa itu dihapus, artikel relevan Semantic Search naik dari 2 menjadi 5.",
        "Skor 10 hasil teratasnya hanya berselisih 0,011, jadi pergeseran kecil sudah mengubah urutan.",
        "BM25 lebih tepat karena kata “kelas”, “layak”, dan “belajar” memang tertulis di berita kerusakan sekolah.",
    ],
}
