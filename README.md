# Dashboard Dinamis Ensemble Clustering UMKM Jawa Timur (MV vs EAC · Composite Ranking)

Dashboard Streamlit yang **menjalankan langsung** seluruh skenario pengujian proposal dari data yang diunggah:

1. **Praproses**: hapus duplikat, konversi angka, tahun 0 = missing, jumlah sertifikasi, status NIB, imputasi
   (median/modus), lama usaha, encoding biner, log1p (omset, biaya, gaji), dan Min-Max.
2. **Skenario 1**: base clustering K-Means, K-Prototypes, K-Medoids (Gower) pada data dengan dan tanpa normalisasi,
   K = 2–10 (54 partisi); versi dengan SC rata-rata tertinggi dipakai berikutnya.
3. **Skenario 2**: Majority Voting (Hungarian Algorithm + suara terbanyak) K = 2–10, K optimal dengan mean rank SC, DBI, CHI.
4. **Skenario 3**: EAC (co-association + AHC average linkage) K = 2–10, K optimal dengan mean rank.
5. **Skenario 4**: composite ranking (mean rank) MV vs EAC pada K optimal masing-masing (seri → prioritas SC),
   analisis sensitivitas berupa peringkat gabungan 18 hasil MV dan EAC pada K = 2–10 (K yang ditampilkan bisa dipilih), peringkat K = 2–10
   tiap metode, dan uji stabilitas ARI N = 30 run (P = 435 pasangan).
6. **Profil klaster** metode terpilih dan **Cek UMKM Baru** (penempatan satu UMKM ke klaster terdekat).

### Perubahan v9 (dari v7)

- **Nama profil klaster** dibentuk otomatis: Usaha + skala dominan (PP No. 7 Tahun 2021, dari omset tahunan mayoritas
  anggota) + satu ciri khas yang diperiksa berurutan: Formal (mayoritas ber-NIB) → Konvensional (mayoritas belum online)
  → Lancar (mayoritas tanpa kesulitan usaha) → Digital (selain itu). Pada data update: Usaha Kecil Formal, Usaha Mikro
  Digital, Usaha Kecil Lancar, Usaha Mikro Konvensional (urut Klaster 1–4).
- Kolom **SKALA_USAHA** di data bersih (hanya untuk interpretasi, tidak dipakai dalam pemodelan); label omset menjadi
  "Omset Tahunan (Rp)".
- Halaman Profil: kartu klaster dengan nama profil, skala dominan dan kemurniannya, serta usulan pembinaan awal per nama
  profil; tab baru **Karakteristik variabel** (pilih satu variabel) dan **Skala usaha** (komposisi skala dan omset tahunan
  dengan batas Rp2 M dan Rp15 M); tab MDS 2D berganti nama menjadi **Sebaran klaster**.
- Nama profil juga tampil di Beranda, Cek UMKM Baru, dan unduhan Excel (sheet baru "Skala usaha per klaster").
- Hasil tersimpan (.umkm) dari v7 tetap bisa dimuat; skala usaha dihitung ulang otomatis.

Semua fungsi, parameter, dan seed (42 untuk hasil utama, 0–29 untuk uji stabilitas) disalin dari notebook versi composite
ranking. Pada data 2.000 baris, hasilnya identik dengan notebook: 1.368 UMKM, versi Dengan Normalisasi, K optimal MV = 4,
K optimal EAC = 4, mean rank MV 1,67 vs EAC 1,33 → EAC (K = 4), ARI MV 0,9942 dan EAC 0,9962.

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Buka http://localhost:8501, masuk ke menu **Unggah & Jalankan**, unggah berkas data awal (format sama dengan
`dataset_umkmjatim_full2000.xlsx`), lalu klik:

- **Tahap 1 · Clustering & composite ranking**: praproses dan Skenario 1–4 (tanpa ARI).
- **Tahap 2 · Uji stabilitas ARI**: 30 run base clustering + konsensus pada K optimal MV dan EAC.

Lama proses untuk 2.000 baris di lingkungan uji (2 CPU): Tahap 1 sekitar 1–1,5 menit dan Tahap 2 sekitar 1,2–2 menit.
Di laptop biasanya serupa atau lebih cepat; di Streamlit Community Cloud bisa lebih lama karena CPU dibagi.
Jangan berpindah menu saat proses berjalan.

## Menyimpan hasil agar tidak perlu menjalankan ulang

Ada dua cara, dan keduanya tidak memerlukan data ikut diunggah ke GitHub.

**1. Berkas hasil (.umkm) — berlaku di laptop maupun di Streamlit Cloud.** Setelah analisis selesai, klik
**Unduh berkas hasil (.umkm)** di menu **Unggah & Jalankan**; berkas tersimpan di folder unduhan (Downloads) perangkat
pengguna. Lain kali, buka bagian **Punya berkas hasil (.umkm)?** lalu unggah berkas tersebut: seluruh menu langsung
terisi tanpa menjalankan ulang dan tanpa mengunggah data awal. Unduh setelah Tahap 2 selesai agar uji stabilitas ARI
ikut tersimpan. Berkas .umkm tidak memuat nama pemilik, nama usaha, dan nomor NIB, tetapi tetap berisi data UMKM
(ID binaan dan nilai variabel), jadi jangan dibagikan. Formatnya ZIP berisi tabel Parquet dan array NumPy sehingga
aman dibuka (tidak menjalankan kode).

**2. Folder hasil_tersimpan — hanya saat aplikasi dijalankan di komputer sendiri.** Sakelar **Simpan hasil di laptop
ini** (aktif secara bawaan) menyimpan hasil ke folder `hasil_tersimpan/`; cukup unggah berkas data yang sama dan hasil
langsung dimuat. Saat aplikasi berjalan di Streamlit Community Cloud, sakelar ini otomatis tidak ditampilkan dan tidak
ada hasil yang disimpan di server.

## Menu

1. Beranda · ringkasan keputusan dan alur pengujian
2. Unggah & Jalankan · unggah berkas, tombol Tahap 1 dan Tahap 2, unduh seluruh hasil (Excel), data dan praproses
3. Skenario 1 · Skala Data
4. Skenario 2–3 · MV dan EAC (kurva SC/DBI/CHI, peringkat K = 2–10 dan mean rank per K)
5. Skenario 4 · Composite Ranking (peringkat pada K optimal, peringkat K = 2–10, analisis sensitivitas, uji stabilitas ARI)
6. Profil Klaster (kartu klaster, tabel profil ringkas, sebaran MDS, sektor usaha, anggota klaster)
7. Cek UMKM Baru

## Struktur

```
app.py                  navigasi 7 menu, logo, status di sidebar
pipeline.py             alur penelitian lengkap (Tahap 1 dan Tahap 2), disalin dari notebook komposit
berkas_hasil.py         format berkas hasil .umkm (simpan dan muat tanpa pickle)
utils.py                penyimpanan hasil, tabel peringkat, grafik, profil, penempatan UMKM baru, unduhan Excel
tema.py                 CSS, template grafik Plotly, logo, kartu
halaman/                tujuh halaman
static/                 logo UTM, FT, SI dan font Plus Jakarta Sans (lisensi OFL)
.streamlit/config.toml  tema dan batas unggah 50 MB
```

## Kerahasiaan data

Folder aplikasi yang dibagikan **tidak berisi data UMKM**. Saat aplikasi berjalan, data ada di memori; bila dijalankan di
komputer sendiri dan sakelar **Simpan hasil di laptop ini** aktif, hasil juga disimpan di folder `hasil_tersimpan/`.
Di Streamlit Cloud tidak ada hasil yang disimpan ke server. Hasil disimpan per isi berkas,
sehingga pengguna lain hanya bisa melihat hasil bila mengunggah berkas yang sama persis. Nama pemilik, nama usaha, dan nomor NIB tidak
pernah ditampilkan, termasuk di berkas Excel unduhan. Setelah duplikat dihapus, setiap UMKM diberi kode Identitas UMKM
(UMKM0001 dst.) tepat setelah kolom ID binaan. Jangan mengunggah data mentah ke repositori publik.

## Catatan

- Bila halaman dimuat ulang (refresh) atau aplikasi dibuka lagi, unggah ulang berkas yang sama: hasil yang sudah dihitung
  langsung dipakai lagi (setelah aplikasi ditutup, hanya bila hasil disimpan di laptop).
- Usulan pembinaan awal disusun otomatis dari persentase YA tiga variabel biner dan perlu ditinjau pakar.
