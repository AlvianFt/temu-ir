# Kriteria relevansi Tugas 3

Ada 10 topik. Setiap topik punya satu query kata kunci (Q01-Q10, sama dengan Tugas 2)
dan satu query parafrase (Q11-Q20). Keduanya mewakili kebutuhan informasi yang sama,
sehingga memakai label relevansi yang sama.

## Aturan umum

1. Nilai berdasarkan judul **dan isi** artikel, bukan kecocokan kata di judul.
2. **Relevan (1):** artikel membahas kebutuhan informasi topik secara substansial, yaitu
   sebagai pokok berita atau sebagai bagian tersendiri yang memberi informasi berguna.
3. **Tidak relevan (0):** topik hanya disebut sekilas, menjadi latar, contoh, atau tautan,
   atau kata yang sama dipakai untuk hal lain.
4. Istilah berbeda dengan maksud sama tetap relevan, misalnya "SDN" dan "sekolah".
5. Jangan melihat metode atau peringkat asal kandidat saat menilai.
6. Kasus di batas aturan ditandai **ragu** dan diputuskan oleh penilai.

## Kriteria per topik

| Topik | Query | Relevan jika | Tidak relevan jika |
|---|---|---|---|
| T01 | Q01, Q11 | Membahas program Sekolah Rakyat: tujuan, pembangunan, pelaksanaan, siswa, guru, atau kritiknya. | Sekolah Rakyat hanya satu butir dalam daftar program atau anggaran. |
| T02 | Q02, Q12 | Membahas pembiayaan MBG dari anggaran pendidikan: besaran, putusan MK, pemisahan pos, atau dampaknya. | Membahas MBG tanpa kaitan dengan anggaran pendidikan, atau anggaran pendidikan tanpa pembahasan MBG. |
| T03 | Q03, Q13 | Membahas ijazah, kelulusan SMA, atau syarat pendidikan Gibran, termasuk gugatan dan putusannya. | Membahas Gibran tanpa persoalan pendidikan, atau ijazah orang lain. |
| T04 | Q04, Q14 | Membahas gaji, upah, tunjangan, atau kesejahteraan guru. | Membahas guru tanpa penghasilan atau kesejahteraan, hanya menyebutnya sebagai satu tuntutan singkat, atau khusus membahas dosen. |
| T05 | Q05, Q15 | Membahas keracunan atau gangguan kesehatan akibat makanan MBG yang tidak aman: kasus, jumlah korban, atau tanggapannya. | Membahas MBG tanpa kasus tersebut, atau hanya menyebutnya sekilas. |
| T06 | Q06, Q16 | Membahas sekolah swasta yang digratiskan atau dibiayai pemerintah bagi siswanya, baik program maupun usulan. | Membahas sekolah gratis tanpa membahas swasta, atau sekolah swasta tanpa pembebasan biaya. |
| T07 | Q07, Q17 | Membahas aturan, batasan, atau pengendalian penggunaan AI oleh siswa atau di sekolah. | Membahas pelatihan, manfaat, atau produk AI tanpa pengaturan penggunaannya. |
| T08 | Q08, Q18 | Membahas beasiswa atau bantuan biaya pendidikan yang diterima siswa atau mahasiswa, termasuk KIP Kuliah, KJMU, KJP, dan PIP. | Hanya menyebut beasiswa dalam riwayat hidup tokoh atau daftar program, atau membahas sekolah gratis secara umum. |
| T09 | Q09, Q19 | Membahas kondisi ruang atau bangunan sekolah yang rusak atau tidak layak, atau perbaikannya. | Membahas mutu atau pembangunan sekolah baru tanpa kerusakan, atau hanya menyebutnya sekilas. |
| T10 | Q10, Q20 | Membahas peringatan Hardiknas 2026: upacara, tema, atribut, ucapan, sejarah, atau kegiatan dan aksi dalam rangka peringatan itu. | Hardiknas hanya menjadi keterangan waktu atau latar pernyataan tentang hal lain. |

## Pengumpulan kandidat

Kandidat berasal dari gabungan Top-20 keempat metode (TF-IDF, BM25, Semantic, dan Hybrid)
untuk kedua query tiap topik,
semua artikel berlabel relevan di Tugas 2, artikel yang istilah topiknya muncul di isi,
serta tambahan dari pembacaan semua judul dan pencarian istilah padanan.
Totalnya 509 pasangan topik-artikel dari 246 artikel.
Artikel di luar kandidat dianggap tidak relevan.
