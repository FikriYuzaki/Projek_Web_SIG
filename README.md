# SIG Web Fasilitas Pendidikan Kota Medan (Tahap 1 & Tahap 2)

Aplikasi SIG Web interaktif berbasis **Leaflet.js** untuk memetakan persebaran **36 fasilitas pendidikan dan perpustakaan publik di 21 kecamatan Kota Medan** guna mendukung pemantauan pemerataan akses pendidikan, dilengkapi modul **Evaluasi Kualitas Data Spasial & Visualisasi Sebaran Error (Tahap 2)**.

- **Live Demo:** https://fikriyuzaki.github.io/Projek_Web_SIG/
- **Laporan Uji Kualitas Lengkap:** [`docs/laporan-uji-kualitas.md`](docs/laporan-uji-kualitas.md)
- **Repositori GitHub:** https://github.com/FikriYuzaki/Projek_Web_SIG.git
- **Mata Kuliah:** Pengembangan SIG Web — Dr. Syahriol Sitorus, M.IT
- **Penyusun:** M. Fikri Ramadhan Sembiring (241712027)

---

## Kaitan SDG (Sustainable Development Goals)

- **Tahap 1 — SDG 9 (Industri, Inovasi & Infrastruktur) & SDG 11 (Kota dan Permukiman yang Berkelanjutan):** Menghadirkan infrastruktur peta web terbuka yang ringan, responsif, dan mudah diakses lintas perangkat untuk memvisualisasikan distribusi fasilitas pendidikan dan ruang literasi publik di 21 kecamatan Kota Medan, mendukung perencanaan tata ruang kota yang inklusif.
- **Tahap 2 — SDG 4 (Pendidikan Berkualitas) & SDG 12 (Konsumsi & Produksi yang Bertanggung Jawab):** Memastikan keandalan geometris, ketepatan klasifikasi, dan kelengkapan atribut pendidikan (`jenjang`, `jumlah_murid`, `akreditasi`) melalui uji kualitas berbasis *ground truth* serta pelaporan keterbatasan (*Limitations*) yang transparan agar keputusan pemerataan layanan pendidikan berlandaskan data yang bertanggung jawab dan dapat direproduksi.

---

## Fitur Utama (Tahap 1 & Visualisasi QA Tahap 2)

- **3 Pilihan Basemap & Layer Control:** *OpenStreetMap*, *CARTO Dark*, dan *Esri Satellite*, dilengkapi kendali nyala/mati untuk layer `Fasilitas Pendidikan`, `Fasilitas Publik (Perpustakaan)`, dan `Sebaran Error Posisi (Uji Tahap 2)`.
- **36 Fasilitas Pendidikan & Publik di 21 Kecamatan Kota Medan:** Terdiri dari 30 fasilitas pendidikan (4 Perguruan Tinggi, 11 SMA, 5 SMK, 5 SMP, 5 SD) dan 6 Perpustakaan Publik dengan *popup* atribut lengkap (`nama`, `kategori`, `jenjang`, `jumlah_murid`, `kecamatan`, `akreditasi`, `alamat`, `sumber`, `tahun_data`, dan koordinat).
- **Filter Jenjang & Pencarian Cepat:** Menyaring fasilitas berdasarkan jenjang pendidikan (`SD`, `SMP`, `SMA`, `SMK`, `Perguruan Tinggi`, `Perpustakaan`) serta pencarian instan berdasarkan nama fasilitas atau kecamatan dengan penghitung fitur dinamis.
- **Interaksi Spasial Pengguna:** Fitur **Geolocation (`Lokasi Saya`)** dengan lingkaran akurasi, alat **Ukur Jarak** multi-titik geodesik, dan alat **Ukur Luas** poligon geodesik (rumus Chamberlain–Duquette) beserta tombol `Bersihkan`.
- **Visualisasi Sebaran Error Posisi (Tahap 2):** Menampilkan 60 titik uji posisi (*stratified random sampling* 4 strata) dengan kode warna magnitudo error (`≤ 1,5 m`, `1,5–2,5 m`, `> 2,5 m`), vektor pergeseran (eksagerasi 35×), dan *popup* detail `dx`, `dy`, `error_2d`, serta metode *ground truth*.
- **Panel Ringkasan QA Interaktif:** Tombol `Ringkasan QA` memuat langsung metrik terbaru dari `data/ringkasan_qa.json` (CE90, RMSE 2D, OA, Kappa, Completeness, Topologi, diagnosis dominasi error acak vs bias, dan Skor Audit 7 Dimensi).
- **Legenda Collapsible, Atribusi & Responsif 375px:** Legenda dapat dibuka/tutup untuk menghemat ruang layar ponsel, kontras teks terverifikasi, atribusi basemap & sumber data lengkap, serta teruji pada lebar layar **375px**.

---

## Ringkasan Metadata Kualitas Data (Tahap 2)

Seluruh metrik di bawah ini bersumber langsung dari [`data/ringkasan_qa.json`](data/ringkasan_qa.json) untuk skala peta target **1:5.000** (`60` titik uji posisi, `120` poligon uji klasifikasi, dan `36` fitur GeoJSON):

| Metrik | Hasil | Ambang Target | Status |
| --- | :---: | :---: | :---: |
| **RMSE 2D** | `1,3121 m` (`RMSE_x = 0,9350 m`, `RMSE_y = 0,9205 m`) | — | Terukur (Dominasi Error Acak, rasio bias `3,05%`) |
| **CE90** | **`1,9911 m`** | `≤ 2,50 m` (skala 1:5.000) | **Lulus** (margin `0,5089 m`) |
| **Overall Accuracy (OA)** | **`91,67%`** (`110/120` poligon) | `≥ 85,00%` | **Lulus** |
| **Cohen's Kappa ($\kappa$)** | **`0,8882`** (*Almost Perfect*) | `≥ 0,80` | **Lulus** |
| **Completeness** | **`100,00%`** (`360/360` sel wajib) | `≥ 95,00%` | **Lulus** |
| **Validitas & Keunikan** | **`100,00%`** (`36/36` valid; `0` duplikasi) | `100%` / `0` duplikasi | **Lulus** |
| **Error Topologi** | **`0`** (`0` sliver, `0` gap, `0` overlap) | `0` | **Lulus** |
| **Skor Audit 7 Dimensi** | **`97,03 / 100`** | `≥ 85` | **Sangat Baik** (*Layak dianalisis & dipublikasikan*) |

> Catatan detail mengenai elips kesalahan 90%, matriks konfusi 4×4, analisis klaster pesisir Medan Utara (termasuk 1 titik *outlier* `ICP-023` sebesar `2,6138 m`), grafik SVG, **Limitations**, serta rekomendasi perbaikan tersedia lengkap di [`docs/laporan-uji-kualitas.md`](docs/laporan-uji-kualitas.md).

---

## Struktur Folder Proyek

```text
Projek_Web_SIG/
├── index.html                        # Halaman utama peta web interaktif Leaflet
├── css/
│   └── style.css                     # Styling tema gelap kontras tinggi & responsif (375px)
├── js/
│   └── app.js                        # Peta Leaflet, layer control, filter, ukur jarak/luas, error layer & panel QA
├── data/
│   ├── fasilitas.geojson             # 36 fitur fasilitas pendidikan & publik (21 kecamatan Kota Medan)
│   ├── hasil_uji_posisi.csv          # 60 titik uji posisi berstrata (dx, dy, ground truth RTK & orthophoto)
│   ├── hasil_uji_klasifikasi.csv     # 120 poligon sampel uji klasifikasi (4 strata × 4 kelas)
│   └── ringkasan_qa.json             # Ringkasan eksak hasil perhitungan QA & Audit 7 Dimensi
├── scripts/
│   └── evaluasi_kualitas.py          # Skrip Python reproduksibel untuk menghitung metrik & membuat grafik SVG
├── docs/
│   ├── laporan-uji-kualitas.md       # Laporan lengkap evaluasi kualitas data, analisis error & Limitations
│   └── assets/
│       ├── plot_residual_posisi.svg  # Grafik sebar dx vs dy, lingkaran CE90 & batas 2,50 m
│       ├── matriks_konfusi.svg       # Heatmap matriks konfusi 4×4 (OA, PA, UA, Kappa)
│       └── error_per_strata.svg      # Perbandingan RMSE/CE90 per strata & profil skor 7 dimensi
└── README.md                         # Dokumentasi proyek, metadata kualitas & panduan publikasi
```

---

## Cara Menjalankan Secara Lokal

### 1. Menjalankan Aplikasi Peta Web
1. Clone repositori:
   ```bash
   git clone https://github.com/FikriYuzaki/Projek_Web_SIG.git
   cd Projek_Web_SIG
   ```
2. Jalankan *local HTTP server* (misalnya ekstensi **Live Server** di VS Code atau Python bawaan) agar pemuatan `fetch('data/fasilitas.geojson')`, `data/hasil_uji_posisi.csv`, dan `data/ringkasan_qa.json` tidak terblokir kebijakan CORS browser:
   ```bash
   python -m http.server 8000
   ```
3. Buka `http://localhost:8000` di browser (uji tampilan desktop dan mobile 375px melalui DevTools).

### 2. Memverifikasi Ulang Perhitungan Kualitas Data (Tahap 2)
Untuk menghitung ulang seluruh metrik QA (`data/ringkasan_qa.json`) dan menghasilkan kembali grafik vektor SVG di `docs/assets/`:
```bash
python scripts/evaluasi_kualitas.py
```

---

## Panduan Publikasi ke GitHub Pages

1. Pastikan seluruh perubahan telah di-*commit* dan di-*push* ke branch `main` repositori publik `https://github.com/FikriYuzaki/Projek_Web_SIG.git`:
   ```bash
   git add .
   git commit -m "Proyek SIG Web Tahap 1 dan 2: Peta Interaktif & Evaluasi Kualitas Data"
   git push -u origin main
   ```
2. Di halaman repositori GitHub, buka **Settings → Pages**.
3. Pada bagian **Build and deployment**, pilih *Source*: **Deploy from a branch**, tentukan branch **`main`** dan folder **`/ (root)`**, lalu klik **Save**.
4. Tunggu 1–2 menit hingga situs aktif di **https://fikriyuzaki.github.io/Projek_Web_SIG/**, kemudian verifikasi peta, layer error posisi, panel `Ringkasan QA`, dan tampilan responsif pada lebar layar **375px**.
