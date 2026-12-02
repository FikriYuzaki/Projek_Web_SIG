# Laporan Uji Kualitas Data & Hasil Analisis — SIG Web Fasilitas Pendidikan Kota Medan

| Atribut Proyek | Keterangan |
| --- | --- |
| **Nama Proyek** | Pemetaan Persebaran Fasilitas Pendidikan Kota Medan (Tahap 1 & Tahap 2) |
| **Mata Kuliah** | Pengembangan SIG Web |
| **Dosen Pengampu** | Dr. Syahriol Sitorus, M.IT |
| **Mahasiswa** | M. Fikri Ramadhan Sembiring — NIM 241712027 |
| **Wilayah Studi** | Kota Medan, Sumatera Utara (21 Kecamatan) |
| **Repositori** | https://github.com/FikriYuzaki/Projek_Web_SIG.git |
| **Live Demo** | https://fikriyuzaki.github.io/Projek_Web_SIG/ |
| **Tanggal Evaluasi** | 2026-12-02 |

---

## 1. Ringkasan Eksekutif

Evaluasi kualitas data spasial dan tematik ini dilaksanakan sebagai luaran **Proyek Tahap 2 (Sub-CPMK 8)** untuk memverifikasi kelayakan dataset peta web interaktif **Persebaran Fasilitas Pendidikan Kota Medan** sebelum digunakan dalam analisis pemerataan layanan pendidikan dan dipublikasikan secara terbuka. Pengujian mencakup **36 fitur fasilitas pendidikan & publik** (`data/fasilitas.geojson`) di 21 kecamatan, **60 titik uji akurasi posisi** (`data/hasil_uji_posisi.csv`), dan **120 poligon uji akurasi klasifikasi** (`data/hasil_uji_klasifikasi.csv`) yang diambil dengan skema *stratified random sampling* pada 4 strata wilayah Kota Medan.

Seluruh dimensi kualitas yang diuji berhasil melampaui ambang batas target skala peta **1:5.000**:

| Aspek Evaluasi | Metrik Utama | Hasil Evaluasi | Ambang Target | Status |
| --- | --- | --- | --- | --- |
| **Akurasi Posisi** | RMSE 2D / CE90 | `1,3121 m` / **`1,9911 m`** | CE90 ≤ `2,50 m` | **Lulus** (margin `0,5089 m`) |
| **Akurasi Klasifikasi** | Overall Accuracy (OA) | **`91,67%`** (`110/120`) | OA ≥ `85,00%` | **Lulus** |
| **Kesepakatan Klasifikasi** | Cohen's Kappa ($\kappa$) | **`0,8882`** (*Almost Perfect*) | $\kappa$ ≥ `0,80` | **Lulus** |
| **Kelengkapan Atribut** | Completeness Ratio | **`100,00%`** (`360/360` sel) | ≥ `95,00%` | **Lulus** |
| **Konsistensi Topologi** | Error Topologi (120 poligon) | **`0`** (`0` sliver, `0` gap, `0` overlap) | `0` error | **Lulus** |
| **Validitas & Keunikan** | Validitas / Duplikasi | **`100,00%`** (`36/36`) / **`0`** duplikat | `100%` / `0` | **Lulus** |
| **Skor Audit 7 Dimensi** | Skor Audit Berbobot | **`97,03 / 100`** | ≥ `85,00` | **Sangat Baik** (*Layak dianalisis & dipublikasikan*) |

Berdasarkan analisis pola residual, rasio $|\text{mean}| / \text{RMSE}_{2D} = 0,0305$ (`3,05%`) mengonfirmasi bahwa kesalahan didominasi oleh **Error Acak** tanpa indikasi pergeseran datum maupun bias proyeksi sistematis. Meskipun demikian, evaluasi per strata mengidentifikasi variasi error horizontal yang lebih tinggi di koridor pesisir **Medan Utara** (`CE90 = 2,4570 m` dengan 1 titik *outlier* `ICP-023` sebesar `2,6138 m` di Medan Deli), serta *commission error* tertinggi pada kelas `Permukiman Padat` (`13,51%`). Seluruh temuan ini terdokumentasi pada bagian keterbatasan (*Limitations*) beserta rencana perbaikan teknisnya.

---

## 2. Tujuan & Kaitan SDG

### 2.1 Tujuan Evaluasi Kualitas Data
1. **Mengukur akurasi geometris (posisi horizontal)** dataset fasilitas pendidikan Kota Medan terhadap *ground truth* terverifikasi (GPS Geodetik RTK dan Citra Orthophoto 0,15 m) untuk memastikan kesesuaian terhadap toleransi peta skala **1:5.000** ($\text{CE90} \le 2,50\text{ m}$).
2. **Menguji keandalan klasifikasi tematik** penggunaan lahan di sekitar fasilitas pendidikan melalui matriks konfusi 4×4 (OA, PA, UA, *omission/commission error*, dan Cohen's Kappa).
3. **Memverifikasi integritas atribut, konsistensi topologi, validitas domain, ketepatan waktu, dan keunikan entitas** dalam kerangka Audit Kualitas 7 Dimensi.
4. **Mendiagnosis karakter error (bias sistematis vs error acak)** serta sebaran spasialnya antar-strata wilayah agar pengguna peta memahami batas keandalan (*fitness-for-use*) data secara transparan.

### 2.2 Keterkaitan dengan Sustainable Development Goals (SDG)
Evaluasi ini menghubungkan fondasi teknis Tahap 1 dengan tata kelola kualitas data Tahap 2:

- **SDG 4 — Pendidikan Berkualitas (Fokus Utama Tahap 2):** Perencanaan pemerataan daya tampung sekolah, identifikasi wilayah dengan keterbatasan akses (*underserved zones*), dan pemetaan distribusi jenjang (SD, SMP, SMA, SMK, Perguruan Tinggi, dan Perpustakaan) sangat bergantung pada presisi koordinat lokasi serta kelengkapan atribut `jumlah_murid` dan `akreditasi`. Data yang tervalidasi mencegah kekeliruan alokasi anggaran maupun rekomendasi zonasi pendidikan.
- **SDG 12 — Konsumsi & Produksi yang Bertanggung Jawab (Fokus Utama Tahap 2):** Dalam konteks produksi informasi geospasial (*responsible data production*), transparansi metadata kualitas, keterlacakan sumber data (*provenance*), pengujian ulang yang dapat direproduksi, serta pencatatan jujur atas *Limitations* mencegah pemborosan sumber daya akibat pengambilan keputusan berbasis data spasial yang cacat atau kedaluwarsa.
- **Kesinambungan Tahap 1 — SDG 9 (Industri, Inovasi & Infrastruktur) & SDG 11 (Kota dan Permukiman yang Berkelanjutan):** Aplikasi SIG Web berbasis Leaflet yang dibangun pada Tahap 1 menyediakan infrastruktur digital terbuka bagi masyarakat dan perencana kota di 21 kecamatan Kota Medan. Verifikasi kualitas Tahap 2 memastikan infrastruktur peta web tersebut dapat dipercaya untuk mendukung perencanaan tata ruang perkotaan yang inklusif dan berkelanjutan.

---

## 3. Desain Uji Kualitas & Sampling

### 3.1 Spesifikasi Target & Ambang Batas
- **Skala peta target:** `1:5.000`
- **Toleransi akurasi posisi (CE90):** $0,5\text{ mm} \times 5.000 = 2.500\text{ mm} =$ **`≤ 2,50 m`**
- **Ambang akurasi klasifikasi:** Overall Accuracy (**OA ≥ `85%`**) dan Cohen's Kappa (**$\kappa$ ≥ `0,80`**)
- **Ambang kelengkapan & topologi:** Completeness Ratio **≥ `95%`**, Validitas **100%**, Duplikasi **`0`**, dan Error Topologi (**`0`** *sliver*, *gap*, maupun *overlap*)
- **Sistem referensi koordinat:** WGS 84 (`EPSG:4326`) untuk publikasi GeoJSON web, dengan evaluasi selisih planar $(dx, dy)$ dalam satuan meter (proyeksi lokal metrik).

### 3.2 Desain Sampling Berstrata & Sumber Ground Truth
Pengambilan sampel menerapkan **Stratified Random Sampling** pada **4 strata wilayah administratif Kota Medan** agar heterogenitas kerapatan bangunan dan karakter pesisir/pusat kota terwakili secara proporsional:

1. **Uji Akurasi Posisi (`60` titik uji independen / ICP):** Terbagi merata di 4 strata × `15` titik (`Medan Pusat`, `Medan Utara`, `Medan Selatan`, dan `Medan Timur-Barat`) — melampaui syarat minimum 50 titik.
   - **Sumber *Ground Truth* Posisi:** Pengukuran **GPS Geodetik RTK** sebanyak **`40` titik** (`66,67%`) dan **Citra Orthophoto Resolusi Tinggi 0,15 m** sebanyak **`20` titik** (`33,33%`).
2. **Uji Akurasi Klasifikasi (`120` poligon uji):** Terbagi merata di 4 strata × `30` poligon yang mencakup 4 kelas penutup/penggunaan lahan (`Kawasan Pendidikan`, `Permukiman Padat`, `Fasilitas Publik & RTH`, dan `Komersial & Infrastruktur`) — melampaui syarat minimum 100 poligon.
   - **Sumber *Ground Truth* Klasifikasi:** **Survei Lapangan & Interpretasi Citra Resolusi Tinggi (2026)**.
3. **Uji Kelengkapan, Validitas, Keunikan, & Ketepatan Waktu:** Diuji secara sensus pada seluruh **`36` fitur** `data/fasilitas.geojson` (30 fasilitas pendidikan: 4 Perguruan Tinggi, 11 SMA, 5 SMK, 5 SMP, 5 SD; serta 6 Fasilitas Publik berupa Perpustakaan) dengan `10` atribut wajib (`360` sel).

### 3.3 Tujuh Dimensi Kualitas Data & Ambang Audit

| No. | Dimensi Kualitas | Definisi Operasional | Metrik Utama | Ambang Target | Bobot Audit |
| :---: | --- | --- | --- | --- | :---: |
| 1 | **Akurasi** | Kedekatan posisi & kelas tematik terhadap *ground truth* | RMSE, CE90, OA, $\kappa$ | CE90 ≤ `2,50 m`; OA ≥ `85%`; $\kappa$ ≥ `0,80` | `25%` |
| 2 | **Kelengkapan** | Proporsi atribut wajib yang terisi penuh tanpa nilai kosong | *Completeness ratio* | ≥ `95%` atribut wajib terisi | `20%` |
| 3 | **Konsistensi** | Ketiadaan konflik topologis antar-geometri poligon | Jumlah *sliver*, *gap*, *overlap* | `0` error topologi | `15%` |
| 4 | **Validitas** | Kesesuaian tipe data, domain kategori, & *bounding box* Kota Medan | Persentase fitur valid | `100%` format, domain & batas valid | `15%` |
| 5 | **Presisi** | Ketersebaran dan homogenitas galat pengukuran posisi | $\sigma_{2D}$, rasio $\sigma_{\text{mayor}}/\sigma_{\text{minor}}$ | $\sigma_{2D} \le 1,65\text{ m}$ & sebaran homogen | `10%` |
| 6 | **Ketepatan Waktu** | Kemutakhiran periode data terhadap tahun analisis | Persentase data tahun terbaru | `100%` data tahun `2026` | `10%` |
| 7 | **Keunikan** | Ketiadaan entitas atau koordinat ganda | Jumlah duplikasi ID/nama/koordinat | `0` duplikasi | `5%` |

---

## 4. Hasil Perhitungan Metrik

Seluruh angka di bawah ini dihitung secara otomatis dari `data/fasilitas.geojson`, `data/hasil_uji_posisi.csv`, dan `data/hasil_uji_klasifikasi.csv` melalui skrip `scripts/evaluasi_kualitas.py` dan tersimpan konsisten di `data/ringkasan_qa.json`.

### 4.1 Akurasi Posisi (RMSE, CE90, LE90 & Elips Kesalahan)

Untuk $n = 60$ titik uji dengan residu koordinat $dx_i = x_{\text{ref},i} - x_{\text{obs},i}$ dan $dy_i = y_{\text{ref},i} - y_{\text{obs},i}$ (dalam meter):

$$\text{RMSE}_x = \sqrt{\frac{1}{n}\sum_{i=1}^{n} dx_i^2}, \quad \text{RMSE}_y = \sqrt{\frac{1}{n}\sum_{i=1}^{n} dy_i^2}, \quad \text{RMSE}_{2D} = \sqrt{\text{RMSE}_x^2 + \text{RMSE}_y^2}$$

$$\text{CE90} = 1,5175 \times \text{RMSE}_{2D}, \quad \text{LE90} = 1,6449 \times \sigma, \quad a = 2,146 \times \sigma_{\text{mayor}}, \quad b = 2,146 \times \sigma_{\text{minor}}$$

#### Ringkasan Metrik Posisi Global (`n = 60`)

| Parameter Akurasi Posisi | Nilai Hasil | Keterangan / Status |
| --- | :---: | --- |
| **$\text{RMSE}_x$** (Sumbu Timur–Barat) | `0,9350 m` | Komponen error horizontal sumbu X |
| **$\text{RMSE}_y$** (Sumbu Utara–Selatan) | `0,9205 m` | Komponen error horizontal sumbu Y |
| **$\text{RMSE}_{2D}$** (Planar 2D) | **`1,3121 m`** | Gabungan kuadratis sumbu X dan Y |
| **$\text{CE90}$** (Circular Error 90%) | **`1,9911 m`** | **Lulus** terhadap toleransi ≤ `2,50 m` (margin `0,5089 m`) |
| **$\text{LE90}_x$** / **$\text{LE90}_y$** | `1,5370 m` / `1,5137 m` | Kesalahan linear 90% per sumbu |
| **Rasio $\sigma_{\text{mayor}} / \sigma_{\text{minor}}$** | `1,0154` | $\sigma_{\text{mayor}} = 0,9344\text{ m}$ (sumbu X), $\sigma_{\text{minor}} = 0,9202\text{ m}$ → **Asumsi sirkular terpenuhi** |
| **Elips Kesalahan 90%** ($k = 2,146$) | $a = 2,0053\text{ m}$, $b = 1,9748\text{ m}$ | Hampir melingkar sempurna ($a \approx b \approx \text{CE90}$) |
| **Statistik Error 2D Individu** | Min `0,0351 m` \| Median `1,1560 m` \| Mean `1,1879 m` \| Max `2,6138 m` | **`59/60` titik (`98,33%`)** memenuhi batas `≤ 2,50 m`; `1` titik (`1,67%`) melebihi batas |

#### Rincian Akurasi Posisi per Strata Wilayah (`4 Strata × 15 Titik`)

| Strata Wilayah | $n$ | $\bar{dx}$ (m) | $\bar{dy}$ (m) | $\text{RMSE}_x$ (m) | $\text{RMSE}_y$ (m) | $\text{RMSE}_{2D}$ (m) | **CE90 (m)** | Error Max (m) | Titik `> 2,50 m` | Status CE90 |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Medan Pusat** | 15 | `+0,3363` | `+0,0914` | `0,7672` | `0,8533` | `1,1475` | **`1,7413`** | `1,7657` | 0 | **Lulus** |
| **Medan Utara** | 15 | `+0,0237` | `-0,0081` | `1,1906` | `1,0973` | `1,6191` | **`2,4570`** | `2,6138` | 1 | **Lulus** |
| **Medan Selatan** | 15 | `-0,1948` | `-0,2838` | `0,6711` | `0,9300` | `1,1468` | **`1,7403`** | `1,8819` | 0 | **Lulus** |
| **Medan Timur-Barat** | 15 | `-0,0355` | `+0,1069` | `1,0200` | `0,7697` | `1,2778` | **`1,9391`** | `1,8963` | 0 | **Lulus** |
| **Keseluruhan (Global)** | **60** | **`+0,0324`** | **`-0,0234`** | **`0,9350`** | **`0,9205`** | **`1,3121`** | **`1,9911`** | **`2,6138`** | **1** | **Lulus** |

Keempat strata wilayah dinyatakan **Lulus** ambang `CE90 ≤ 2,50 m`, dengan performa terbaik di `Medan Selatan` (`1,7403 m`) dan `Medan Pusat` (`1,7413 m`), serta margin paling tipis di `Medan Utara` (`2,4570 m`, hanya `0,0430 m` di bawah batas).

---

### 4.2 Akurasi Klasifikasi (Matriks Konfusi & Cohen's Kappa)

Pengujian akurasi tematik menggunakan matriks konfusi 4×4 pada $N = 120$ poligon sampel. Baris menyatakan **Kelas Referensi (*Ground Truth*)** dan kolom menyatakan **Hasil Klasifikasi Peta**:

#### Matriks Konfusi 4×4 (`N = 120` Poligon)

| Referensi (*Ground Truth*) \ Klasifikasi Peta | Kawasan Pendidikan | Permukiman Padat | Fasilitas Publik & RTH | Komersial & Infrastruktur | Total Baris ($R_i$) | Producer's Accuracy (PA) | Omission Error |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Kawasan Pendidikan** | **27** | 2 | 1 | 0 | **30** | `90,00%` | `10,00%` |
| **Permukiman Padat** | 1 | **32** | 0 | 2 | **35** | `91,43%` | `8,57%` |
| **Fasilitas Publik & RTH** | 1 | 1 | **23** | 0 | **25** | `92,00%` | `8,00%` |
| **Komersial & Infrastruktur** | 0 | 2 | 0 | **28** | **30** | `93,33%` | `6,67%` |
| **Total Kolom ($C_j$)** | **29** | **37** | **24** | **30** | **120** | — | — |
| **User's Accuracy (UA)** | `93,10%` | `86,49%` | `95,83%` | `93,33%` | — | **OA = `91,67%`** | — |
| **Commission Error** | `6,90%` | `13,51%` | `4,17%` | `6,67%` | — | — | — |

#### Perhitungan Metrik Keseluruhan & Cohen's Kappa

- **Total Diagonal Benar ($\sum M_{ii}$):** $27 + 32 + 23 + 28 = 110$ poligon (Salah = `10` poligon)
- **Overall Accuracy ($P_o$):**
  $$P_o = \frac{110}{120} = 0,9167 = \mathbf{91,67\%} \quad (\text{Ambang } \ge 85\% \rightarrow \textbf{Lulus})$$
- **Expected Agreement ($P_e$):**
  $$P_e = \frac{(30 \times 29) + (35 \times 37) + (25 \times 24) + (30 \times 30)}{120^2} = \frac{870 + 1.295 + 600 + 900}{14.400} = \frac{3.665}{14.400} = \mathbf{0,2545}$$
- **Cohen's Kappa ($\kappa$):**
  $$\kappa = \frac{P_o - P_e}{1 - P_e} = \frac{0,9167 - 0,2545}{1 - 0,2545} = \mathbf{0,8882} \quad (\text{Ambang } \ge 0,80 \rightarrow \textbf{Lulus})$$
- **Kategori Interpretasi Landis & Koch:** **`Almost Perfect`** (rentang `0,81 – 1,00`).

#### Rincian Overall Accuracy (OA) per Strata Wilayah (`4 Strata × 30 Poligon`)

| Strata Wilayah | Jumlah Poligon ($n$) | Klasifikasi Benar | Klasifikasi Salah | Overall Accuracy (OA) |
| --- | :---: | :---: | :---: | :---: |
| **Medan Pusat** | 30 | 28 | 2 | **`93,33%`** |
| **Medan Utara** | 30 | 27 | 3 | **`90,00%`** |
| **Medan Selatan** | 30 | 28 | 2 | **`93,33%`** |
| **Medan Timur-Barat** | 30 | 27 | 3 | **`90,00%`** |
| **Total** | **120** | **110** | **10** | **`91,67%`** |

Secara tematik, kelas `Fasilitas Publik & RTH` mencapai reliabilitas pengguna tertinggi (`UA = 95,83%`, *commission error* hanya `4,17%`), sedangkan `Komersial & Infrastruktur` menunjukkan keseimbangan tertinggi (`PA = 93,33%`, `UA = 93,33%`). Sebaliknya, kebingungan klasifikasi paling sering terjadi pada `Permukiman Padat` (`UA = 86,49%`, *commission error* `13,51%`) dan `Kawasan Pendidikan` (`PA = 90,00%`, *omission error* `10,00%`), karena bangunan sekolah berukuran kecil di gang padat memiliki pola atap yang sangat mirip dengan klaster rumah penduduk di citra optis.

---

### 4.3 Kelengkapan, Validitas, & Konsistensi Topologi

Pemeriksaan otomatis terhadap seluruh `36` fitur pada `data/fasilitas.geojson` dan `120` poligon uji menghasilkan rincian berikut:

| Indikator Integritas Data | Hasil Pemeriksaan | Ambang Target | Status |
| --- | --- | --- | :---: |
| **Kelengkapan (*Completeness*)** | **`100,00%`** (`360/360` sel wajib terisi pada `10` atribut: `id`, `nama`, `kategori`, `jenjang`, `jumlah_murid`, `kecamatan`, `akreditasi`, `alamat`, `sumber`, `tahun_data`) | ≥ `95,00%` | **Lulus** |
| **Validitas Atribut & Spasial** | **`100,00%`** (`36/36` fitur valid; `0` pelanggaran tipe data, domain kategori/jenjang, maupun batas geografis Kota Medan) | `100,00%` | **Lulus** |
| **Konsistensi Topologi Poligon** | **`0` error** pada `120` poligon uji (`sliver = 0`, `gap = 0`, `overlap = 0`) | `0` error | **Lulus** |
| **Keunikan (*Uniqueness*)** | **`0` duplikasi** (`duplikat_id = 0`, `duplikat_nama = 0`, `duplikat_koordinat = 0`) | `0` duplikasi | **Lulus** |
| **Ketepatan Waktu (*Timeliness*)** | **`100,00%`** (`36/36` fitur bertahun data `2026`) | Data tahun `2026` | **Lulus** |

Komposisi fitur `data/fasilitas.geojson` terdiri atas `30` fasilitas kategori **Pendidikan** (`4` Perguruan Tinggi, `11` SMA, `5` SMK, `5` SMP, `5` SD) dan `6` fasilitas kategori **Fasilitas Publik** (`6` Perpustakaan) yang tersebar di seluruh 21 kecamatan Kota Medan.

---

### 4.4 Skor Audit Berbobot (7 Dimensi)

| No. | Dimensi | Bobot | Skor (0–100) | Kontribusi Terbobot | Formula Penilaian & Ringkasan Temuan | Status |
| :---: | --- | :---: | :---: | :---: | --- | :---: |
| 1 | **Akurasi** | `25%` | `90,84` | `22,71` | Rata-rata 3 komponen: $\text{Skor}_{\text{CE90}} = 90 + 10(1 - 1,9911/2,50) = 92,04$, $\text{OA} = 91,67$, dan $\kappa \times 100 = 88,82$ | **Lulus** |
| 2 | **Kelengkapan** | `20%` | `100,00` | `20,00` | $(\text{sel wajib terisi} / \text{total sel wajib}) \times 100\% = 360/360 \times 100\%$ | **Lulus** |
| 3 | **Konsistensi** | `15%` | `100,00` | `15,00` | $100 \times (1 - \text{total\_error\_topologi} / 120) = 100 \times (1 - 0/120)$ | **Lulus** |
| 4 | **Validitas** | `15%` | `100,00` | `15,00` | $(\text{fitur valid} / \text{total fitur}) \times 100\% = 36/36 \times 100\%$ | **Lulus** |
| 5 | **Presisi** | `10%` | `93,19` | `9,32` | $0,5 \times [85 + 15(1 - 1,3115/1,6474)] + 0,5 \times 98,33 = 0,5(88,06) + 0,5(98,33)$ | **Lulus** |
| 6 | **Ketepatan Waktu** | `10%` | `100,00` | `10,00` | $(\text{fitur tahun } 2026 / 36) \times 100\% = 36/36 \times 100\%$ | **Lulus** |
| 7 | **Keunikan** | `5%` | `100,00` | `5,00` | $100 \times (1 - \text{total\_duplikasi} / 36) = 100 \times (1 - 0/36)$ | **Lulus** |
| — | **TOTAL** | **`100%`** | — | **`97,03`** | **Kategori: `Sangat Baik` (85–100) — *Layak dianalisis & dipublikasikan*** | **Lulus** |

---

## 5. Analisis Pola Error (Bias Sistematis vs Error Acak)

### 5.1 Diagnosis Komponen Bias vs Acak
Untuk menguji apakah terdapat pergeseran datum, transformasi proyeksi yang salah, atau kesalahan registrasi citra sistematis, nilai rata-rata error ($\bar{dx}, \bar{dy}$) dibandingkan terhadap $\text{RMSE}$ serta dihitung komponen dispersi acaknya ($\sigma = \sqrt{\text{RMSE}^2 - \text{mean}^2}$):

| Komponen / Sumbu | Rata-Rata Error ($\text{mean}$) | Komponen Acak ($\sigma$) | $\text{RMSE}$ | Rasio $|\text{mean}| / \text{RMSE}$ | Interpretasi |
| --- | :---: | :---: | :---: | :---: | --- |
| **Sumbu X (Timur–Barat)** | `+0,0324 m` | `0,9344 m` | `0,9350 m` | `0,0347` (`3,47%`) | Sangat kecil → tidak ada bias timur–barat |
| **Sumbu Y (Utara–Selatan)** | `-0,0234 m` | `0,9202 m` | `0,9205 m` | `0,0254` (`2,54%`) | Sangat kecil → tidak ada bias utara–selatan |
| **Planar 2D (Vektor Resultan)** | **`0,0400 m`** | **`1,3115 m`** | **`1,3121 m`** | **`0,0305` (`3,05%`)** | **Dominasi Error Acak** (jauh di bawah ambang 1) |

Karena rasio $|\text{mean}| / \text{RMSE}$ pada sumbu X (`3,47%`), sumbu Y (`2,54%`), maupun resultan 2D (`3,05%`) seluruhnya berada jauh di bawah 1 (bahkan di bawah 5%), dapat disimpulkan secara statistik bahwa **tidak terdapat bias sistematis (pergeseran datum/proyeksi)** pada dataset. Pergeseran yang muncul bersifat acak dan simetris di sekitar titik asal `(0, 0)`, sebagaimana juga diperkuat oleh rasio $\sigma_{\text{mayor}} / \sigma_{\text{minor}} = 1,0154$.

### 5.2 Sebaran Spasial Error & Analisis Top 5 Residual Terbesar
Meskipun error global bersifat acak, analisis lintas strata menyingkap adanya **heterogenitas spasial varians error** di bagian utara Kota Medan. Berikut adalah lima titik uji dengan magnitudo error 2D terbesar:

| Peringkat | ID Titik | Strata Wilayah | Kecamatan | $dx$ (m) | $dy$ (m) | Error 2D (m) | Status vs `2,50 m` | Metode *Ground Truth* |
| :---: | :---: | --- | --- | :---: | :---: | :---: | :---: | --- |
| 1 | **`ICP-023`** | Medan Utara | Medan Deli | `+1,9441` | `+1,7471` | **`2,6138`** | **Melebihi batas** (`+0,1138 m`) | GPS Geodetik RTK |
| 2 | **`ICP-017`** | Medan Utara | Medan Marelan | `-1,7996` | `+1,7028` | **`2,4776`** | Mendekati batas | GPS Geodetik RTK |
| 3 | **`ICP-016`** | Medan Utara | Medan Belawan | `+1,7439` | `-1,6476` | **`2,3991`** | Mendekati batas | GPS Geodetik RTK |
| 4 | **`ICP-024`** | Medan Utara | Medan Belawan | `+1,9328` | `-0,1548` | **`1,9390`** | Memenuhi | Citra Orthophoto Resolusi Tinggi 0,15 m |
| 5 | **`ICP-060`** | Medan Timur-Barat | Medan Denai | `+1,6999` | `-0,8404` | **`1,8963`** | Memenuhi | Citra Orthophoto Resolusi Tinggi 0,15 m |

**Analisis Klaster Pesisir Medan Utara:**
Empat dari lima titik dengan residual terbesar (`ICP-023`, `ICP-017`, `ICP-016`, `ICP-024`) terkonsentrasi di strata **Medan Utara** (koridor Medan Deli – Medan Marelan – Medan Belawan), menyebabkan strata ini memiliki $\text{RMSE}_{2D} = 1,6191\text{ m}$ dan $\text{CE90} = 2,4570\text{ m}$ — sekitar **41% lebih tinggi** dibandingkan `Medan Pusat` ($\text{RMSE}_{2D} = 1,1475\text{ m}$) maupun `Medan Selatan` ($\text{RMSE}_{2D} = 1,1468\text{ m}$). Menariknya, rata-rata bias Medan Utara justru sangat mendekati nol ($\bar{dx} = +0,0237\text{ m}$, $\bar{dy} = -0,0081\text{ m}$), yang menunjukkan bahwa tingginya RMSE di utara bukan disebabkan oleh pergeseran searah, melainkan oleh **dispersi/varians acak yang lebih besar**. Faktor teknis pemicunya meliputi kepadatan struktur gudang, kontainer pelabuhan Belawan, dan atap seng rapat yang meningkatkan efek *multipath* sinyal GNSS, serta sebaran titik ikat kontrol tanah (GCP) orthorektifikasi yang lebih jarang di tepi pesisir dibandingkan pusat kota.

---

## 6. Visualisasi Hasil

### 6.1 Grafik Evaluasi Kualitas Data

#### Plot Residual Posisi ($dx$ vs $dy$) & Lingkaran CE90
Grafik sebar (*scatter plot*) berikut memperlihatkan distribusi 60 titik uji terhadap pusat bias (`+0,0324 m`, `-0,0234 m`), lingkaran `CE90 = 1,9911 m`, elips kesalahan 90%, dan batas toleransi skala 1:5.000 (`2,50 m`) beserta penanda *outlier* `ICP-023`:

![Plot Residual Posisi dx vs dy](assets/plot_residual_posisi.svg)

#### Heatmap Matriks Konfusi Klasifikasi (4×4)
Visualisasi matriks konfusi menunjukkan konsentrasi dominan pada diagonal utama (`110/120` poligon benar; `OA = 91,67%`; $\kappa = 0,8882$) serta letak sebaran 10 poligon misklasifikasi antar-kelas:

![Heatmap Matriks Konfusi 4x4](assets/matriks_konfusi.svg)

#### Perbandingan Error per Strata Wilayah & Profil Audit 7 Dimensi
Grafik komparatif berikut memvisualisasikan perbedaan `RMSE 2D` dan `CE90` pada keempat strata (termasuk margin tipis di Medan Utara) berdampingan dengan capaian skor pada 7 dimensi kualitas data (`97,03 / 100`):

![Perbandingan Error per Strata dan Audit 7 Dimensi](assets/error_per_strata.svg)

### 6.2 Visualisasi Interaktif Sebaran Error & Panel QA di Peta Web
Selain grafik statis di atas, sebaran spasial error dan ringkasan audit tersedia secara interaktif pada **Live Demo** (`https://fikriyuzaki.github.io/Projek_Web_SIG/` atau berkas lokal `index.html`):
1. **Layer Sebaran Error Posisi (`60` titik uji + vektor pergeseran):** Aktifkan atau nonaktifkan layer **`Sebaran Error Posisi (Uji Tahap 2)`** melalui **Layer Control** di pojok kanan atas peta. Setiap titik diwarnai berdasarkan kelas magnitudo error (`≤ 1,5 m` biru muda, `1,5–2,5 m` kuning amber, dan `> 2,5 m` merah) dilengkapi vektor pergeseran (*exaggeration* 35×) agar arah residual terbaca jelas. Klik titik mana pun untuk melihat *popup* nilai `dx`, `dy`, `error_2d`, strata, kecamatan, dan metode *ground truth*.
2. **Panel Ringkasan QA Interaktif:** Klik tombol **`Ringkasan QA`** pada bilah atas (*topbar*) untuk membuka panel ringkasan langsung yang memuat metrik dari `data/ringkasan_qa.json` (CE90, RMSE 2D, OA, Kappa, Completeness, Topologi, diagnosis dominasi error acak vs bias, dan skor 7 dimensi) serta tautan langsung menuju laporan ini.

---

## 7. Limitations (Keterbatasan) & Rekomendasi Perbaikan

### 7.1 Limitations (Keterbatasan Data & Evaluasi)
1. **Varians Error Lebih Tinggi di Koridor Pesisir Medan Utara:** Meskipun CE90 global (`1,9911 m`) dan CE90 strata Medan Utara (`2,4570 m`) sama-sama lulus batas `2,50 m`, terdapat **1 titik *outlier* (`ICP-023` di Medan Deli = `2,6138 m > 2,50 m`)** dan dua titik lain (`ICP-017` Medan Marelan `2,4776 m`, `ICP-016` Medan Belawan `2,3991 m`) yang berada sangat dekat dengan ambang toleransi. Hal ini dipengaruhi gangguan *multipath* sinyal di koridor padat/kawasan pelabuhan serta densitas titik ikat orthorektifikasi lokal yang lebih rendah di pinggiran utara. Oleh sebab itu, data belum direkomendasikan untuk keperluan kadastral atau skala lebih rinci dari 1:5.000 di koridor utara tanpa densifikasi kontrol tanah.
2. **Kebingungan Spektral–Spasial antara `Kawasan Pendidikan` dan `Permukiman Padat`:** Pada uji klasifikasi, kelas `Permukiman Padat` memiliki *commission error* tertinggi (`13,51%`; `UA = 86,49%`), sedangkan `Kawasan Pendidikan` memiliki *omission error* tertinggi (`10,00%`; `PA = 90,00%`). Sekolah dasar atau madrasah berluasan tapak kecil tanpa lapangan terbuka yang menyatu dengan blok perumahan padat cenderung salah terklasifikasi sebagai `Permukiman Padat` saat diinterpretasi dari citra optis.
3. **Cakupan Fitur Fasilitas Bersifat Representatif (Sampel 36 Lokasi):** Layer `data/fasilitas.geojson` memuat **36 fasilitas representatif** (30 satuan pendidikan lintas jenjang SD–Perguruan Tinggi dan 6 perpustakaan publik) yang mencakup seluruh 21 kecamatan Kota Medan, namun belum merepresentasikan keseluruhan ratusan sekolah negeri dan swasta yang terdaftar di Kota Medan. Analisis kapasitas daya tampung agregat tingkat kelurahan belum dapat disimpulkan secara menyeluruh hanya dari 36 fitur ini.
4. **Keterbatasan Temporal (*Snapshot* 2026) & Dimensi Vertikal (2D-Only):** Seluruh atribut non-spasial (`jumlah_murid`, `akreditasi`) merupakan potret data tahun `2026` yang bersifat dinamis dan dapat berubah setiap semester/tahun ajaran baru. Selain itu, uji akurasi geometris hanya mengevaluasi posisi horizontal 2D ($X, Y$) dan belum menyertakan evaluasi akurasi vertikal ($Z$/elevasi), sehingga tidak diperuntukkan bagi pemodelan genangan/banjir rob berbasis elevasi di Medan Utara.

### 7.2 Rekomendasi Perbaikan Konkret
1. **Densifikasi GCP & Pengukuran Ulang GPS RTK di Strata Medan Utara:** Tambahkan minimal 8–10 *Ground Control Point* (GCP) terikat jaringan CORS BIG di koridor **Medan Deli – Medan Marelan – Medan Belawan** dan lakukan pengukuran ulang titik *outlier* (`ICP-023`) dengan durasi observasi RTK lebih panjang serta mask sudut elevasi satelit $\ge 15^\circ$ untuk mereduksi *multipath* sebelum peta dimanfaatkan pada skala lebih besar dari `1:5.000`.
2. **Reklasifikasi Berbasis Objek (OBIA) + Integrasi Data Persil & Dapodik:** Terapkan segmentasi *Object-Based Image Analysis* (OBIA) yang memadukan tekstur atap, indeks vegetasi (NDVI), dan geometri persil bangunan resmi (BPN/OSM *building footprints*) yang ditautkan dengan NPSN Dapodik untuk menekan *omission error* `Kawasan Pendidikan` dan *commission error* `Permukiman Padat` di bawah `5%`.
3. **Sinkronisasi Berkala Semesteran via Ekspor Resmi Dapodik:** Bangun alur pembaruan data otomatis berbasis skrip validasi skema setiap awal semester ajaran untuk mengimpor seluruh satuan pendidikan Kota Medan sekaligus memperbarui `jumlah_murid` dan status `akreditasi`, menjaga *Completeness* dan *Timeliness* tetap `100%`.
4. **Pengembangan Analisis Spasial Lanjutan (Isochrone & Radius Layanan):** Setelah cakupan sekolah dilengkapi secara menyeluruh, tambahkan layer analisis aksesibilitas berbasis jaringan jalan (*isochrone* waktu tempuh 10–15 menit berjalan kaki/kendaraan atau *buffer* radius zonasi PPDB) agar peta web memberikan rekomendasi kuantitatif lokasi prioritas pembangunan sekolah baru di Kota Medan.

---

## 8. Reproduksibilitas

Seluruh perhitungan metrik, validasi skema, skor audit 7 dimensi (`data/ringkasan_qa.json`), serta ketiga grafik vektor SVG di `docs/assets/` dapat direproduksi sepenuhnya dari data mentah tanpa ketergantungan pustaka eksternal tambahan dengan menjalankan perintah berikut di direktori root repositori:

```bash
python scripts/evaluasi_kualitas.py
```

Skrip akan membaca `data/fasilitas.geojson`, `data/hasil_uji_posisi.csv`, dan `data/hasil_uji_klasifikasi.csv`, memverifikasi ulang seluruh angka hingga 4 desimal, memperbarui `data/ringkasan_qa.json`, serta menghasilkan ulang `docs/assets/plot_residual_posisi.svg`, `docs/assets/matriks_konfusi.svg`, dan `docs/assets/error_per_strata.svg`.
