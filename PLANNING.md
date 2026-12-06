# PLANNING.md — Proyek UAS Pemodelan dan Simulasi

## 1. Identitas Proyek & Konteks Akademik
* **Mata Kuliah:** Pemodelan dan Simulasi (3 SKS)
* **Program Studi:** Informatika, Fakultas Matematika dan Ilmu Pengetahuan Alam, Universitas Udayana
* **Dosen Pengampu:** I Gede Surya Rahayuda, M.Kom.
* **Jumlah Anggota Tim:** 5 Orang
* **Judul Kerja Proyek:** *Model Hybrid Peramalan Permintaan dan Prioritas Produk Ritel Menggunakan Integrasi Exponential Smoothing, Analisis Korelasi, dan Simple Additive Weighting (SAW) dengan Simulasi Sensitivitas*
* **Luaran Wajib:**
  1. Laporan Lengkap dalam format `.pdf` (diunggah ke OASE).
  2. Repositori Kode Program lengkap dan dapat direproduksi di GitHub.
  3. Materi Presentasi Tim yang terstruktur dan terbagi merata untuk 5 penyaji.

---

## 2. Latar Belakang & Landasan Ilmiah
Dalam operasional bisnis ritel, pengambilan keputusan terkait prioritas stok (*restock*), alokasi ruang penyimpanan, dan anggaran promosi sering kali dilakukan secara reaktif atau berdasarkan intuisi semata. Pendekatan *Multi-Criteria Decision Making* (MCDM) seperti **Simple Additive Weighting (SAW)** sangat efektif untuk memeringkatkan alternatif produk, tetapi memiliki dua kelemahan klasik jika berdiri sendiri:
1. **Bersifat Statis:** Hanya menilai kinerja masa lalu tanpa memperhitungkan proyeksi permintaan di masa depan.
2. **Pembobotan Subjektif:** Penentuan bobot kriteria ($W_j$) sering kali ditentukan secara manual tanpa dasar matematis yang objektif.

Untuk mengatasi kedua kelemahan tersebut, proyek ini merancang **model pemodelan dan simulasi 3 tahap (*three-stage hybrid model*)**:
* **Tahap 1 — Exponential Smoothing:** Meramalkan nilai penjualan periode berikutnya untuk setiap sub-kategori produk (merujuk pada pendekatan integrasi *forecasting* + SAW oleh Irsyadi et al., 2026; Saputro & Wibisono, 2021; serta evaluasi *Exponential Smoothing* pada Superstore oleh Boyko & Salabay, 2026).
* **Tahap 2 — Analisis Korelasi:** Mengukur kekuatan hubungan linier setiap kriteria terhadap metrik keberhasilan bisnis untuk menghasilkan bobot kriteria ($W_j$) yang objektif.
* **Tahap 3 — Simple Additive Weighting (SAW) & Simulasi Skenario:** Menggabungkan hasil ramalan, atribut operasional, dan bobot objektif untuk menghasilkan peringkat prioritas, lalu menguji ketahanan keputusan melalui **Simulasi *What-If* / Analisis Sensitivitas**.

---

## 3. Audit & Spesifikasi Dataset
* **Nama File Mentah:** `Dataset- Superstore (2015-2018).csv`
* **Volume Data:** 9.994 baris transaksi, 21 kolom, 0 *missing values*.
* **Entitas / Alternatif Keputusan (`Sub-Category`):** 17 sub-kategori produk ritel (*Accessories, Appliances, Art, Binders, Bookcases, Chairs, Copiers, Envelopes, Fasteners, Furnishings, Labels, Machines, Paper, Phones, Storage, Supplies, Tables*).
* **Rentang Waktu Aktual (`Order Date`):** **3 Januari 2014 – 30 Desember 2017** (48 bulan penuh).
  * *Catatan Audit Penting:* Meskipun nama file mencantumkan `(2015-2018)`, tahun 2018 hanya muncul pada sebagian kecil kolom `Ship Date`. Seluruh analisis deret waktu dan narasi laporan wajib menggunakan rentang aktual `Order Date` (**2014–2017 / 48 periode bulanan**).
* **Variabel Numerik Utama:**
  * `Sales` (nilai penjualan per transaksi, rata-rata 229,86).
  * `Quantity` (jumlah unit terjual per transaksi, rata-rata 3,79).
  * `Discount` (persentase diskon diberikan, rata-rata 0,16).
  * `Profit` (keuntungan/kerugian bersih per transaksi, rata-rata 28,66; terdapat nilai negatif).
* **Temuan Frekuensi Deret Waktu:**
  * 11 sub-kategori memiliki transaksi di seluruh 48 bulan.
  * 6 sub-kategori berfrekuensi rendah (seperti *Copiers* dan *Machines*) memiliki beberapa bulan tanpa transaksi (penjualan = `0`). Oleh karena itu, evaluasi akurasi peramalan **wajib** menggunakan **RMSE**, **MAE**, dan **sMAPE** (bukan MAPE standar).

---

## 4. Arsitektur Pipeline Pemodelan & Simulasi

### Tahap 0: Data Ingestion & Preprocessing
1. Memuat `Dataset- Superstore (2015-2018).csv` dengan *encoding* aman (`latin1` / `utf-8`).
2. Mengonversi `Order Date` ke tipe `datetime` dan mengekstrak periode bulanan (`YYYY-MM`).
3. Membentuk tabel deret waktu bulanan (*pivot*) berukuran $48 \text{ bulan} \times 17 \text{ sub-kategori}$ berdasarkan total `Sales`.
4. Melakukan *reindexing* kalender penuh dari `2014-01` hingga `2017-12` sehingga bulan tanpa transaksi terisi eksplisit dengan nilai `0.0`.
5. Membentuk tabel ringkasan atribut per `Sub-Category` (17 baris) yang memuat total `Sales`, total `Profit`, total `Quantity`, rata-rata `Discount`, serta `Profit Margin` ($\frac{\text{Total Profit}}{\text{Total Sales}}$).

### Tahap 1: Peramalan Runtun Waktu (Exponential Smoothing)
* **Pembagian Data (*Train-Test Split*):**
  * Data Latih (*Training*): 36 bulan pertama (`2014-01` s.d. `2016-12`).
  * Data Uji (*Testing/Validation*): 12 bulan terakhir (`2017-01` s.d. `2017-12`).
* **Model yang Diuji:**
  * *Single Exponential Smoothing* (SES) dengan pencarian nilai $\alpha \in [0.1, 0.9]$.
  * *Holt's Linear Trend* / *Holt-Winters Seasonal* (opsional sebagai pembanding jika pola musiman tahunan kuat pada sub-kategori tertentu).
* **Evaluasi Akurasi:** Menghitung RMSE, MAE, dan sMAPE pada 12 bulan data uji untuk masing-masing dari 17 sub-kategori.
* **Output Tahap 1:** Nilai proyeksi penjualan bulan ke-49 (`2018-01`) atau proyeksi total kuartal berikutnya (`Forecast_Sales`) untuk setiap sub-kategori sebagai **Kriteria C1**.

### Tahap 2: Pembobotan Objektif Berbasis Analisis Korelasi
* **Penentuan Kriteria SAW:**
  * **C1 (`Forecast_Sales`):** Proyeksi penjualan dari Tahap 1 — Atribut **Benefit**.
  * **C2 (`Total_Profit` atau `Profit_Margin`):** Tingkat profitabilitas historis — Atribut **Benefit**.
  * **C3 (`Total_Quantity`):** Volume perputaran barang — Atribut **Benefit**.
  * **C4 (`Avg_Discount`):** Rata-rata besaran diskon yang harus diberikan — Atribut **Cost** (semakin kecil diskon yang dibutuhkan untuk menjual barang, semakin sehat marginnya).
* **Variabel Target Korelasi:** Total Pendapatan Historis (`Total_Sales`) untuk menguji kekuatan korelasi tiap kriteria (`Forecast_Sales`, `Profit_Margin`, `Total_Quantity`, dan `Avg_Discount`) tanpa menimbulkan *circularity* antar-variabel.
* **Konversi ke Bobot ($W_j$):**
  $$W_j = \frac{|r_j|}{\sum_{k=1}^{m} |r_k|}$$
  di mana $r_j$ adalah koefisien korelasi Pearson kriteria ke-$j$ terhadap variabel target, sehingga $\sum_{j=1}^{m} W_j = 1$.

### Tahap 3: Pemeringkatan Keputusan (Simple Additive Weighting / SAW)
1. Menyusun matriks keputusan $X$ berukuran $17 \times 4$.
2. Menangani potensi nilai negatif pada kriteria *Benefit* (khususnya jika ada sub-kategori dengan total profit negatif seperti *Tables* atau *Bookcases*) menggunakan pergeseran linier (*min-max shifting*) sebelum normalisasi SAW agar nilai rasio $R_{ij} \in [0, 1]$ tetap valid secara matematis.
3. Menghitung matriks ternormalisasi $R$:
   * Kriteria *Benefit*: $R_{ij} = \frac{X_{ij}}{\max_i(X_{ij})}$
   * Kriteria *Cost*: $R_{ij} = \frac{\min_i(X_{ij})}{X_{ij}}$
4. Menghitung skor preferensi akhir:
   $$V_i = \sum_{j=1}^{m} W_j \cdot R_{ij}$$
5. Mengurutkan 17 sub-kategori dari nilai $V_i$ tertinggi (Prioritas 1) hingga terendah (Prioritas 17).

### Tahap 4: Simulasi Skenario (*What-If* & Analisis Sensitivitas)
Elemen inti mata kuliah **Pemodelan dan Simulasi** diwujudkan melalui 3 skenario eksperimen:
* **Skenario A (Sensitivitas Parameter $\alpha$):** Mengubah parameter pemulusan $\alpha$ pada *Exponential Smoothing* (misal $\alpha = 0.2$, $\alpha = 0.5$, $\alpha = 0.8$) untuk mengamati seberapa besar perubahan proyeksi penjualan memengaruhi urutan Top-5 di SAW.
* **Skenario B (Pergeseran Kebijakan Bisnis / Bobot):** Mensimulasikan kondisi bisnis berbeda—misalnya *Mode Ekspansi Volume* (bobot C1 & C3 dinaikkan +20%) vs. *Mode Efisiensi Margin* (bobot C2 & C4 dinaikkan +20%)—lalu membandingkan pergeseran peringkat menggunakan *Spearman Rank Correlation* ($\rho$).
* **Skenario C (Simulasi Intervensi Diskon):** Mensimulasikan pengurangan rata-rata diskon sebesar 25% pada 3 sub-kategori dengan performa terbawah untuk melihat apakah peringkat prioritasnya meningkat.

---

## 5. Struktur Repositori GitHub yang Direncanakan
```text
pemodelan-simulasi-superstore/
├── PLANNING.md
├── AGENTS.md
├── RULLES.md
├── README.md
├── requirements.txt
├── data/
│   ├── raw/
│   │   └── Dataset- Superstore (2015-2018).csv
│   └── processed/
│       ├── monthly_sales_by_subcategory.csv
│       ├── subcategory_summary_features.csv
│       ├── forecast_results.csv
│       ├── correlation_weights.csv
│       └── saw_ranking_baseline.csv
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── preprocessing.py
│   ├── forecasting.py
│   ├── correlation_weighting.py
│   ├── saw_ranking.py
│   └── simulation.py
├── notebooks/
│   └── 01_full_pipeline_walkthrough.ipynb
├── outputs/
│   ├── figures/
│   └── tables/
├── tests/
│   └── test_pipeline.py
└── main.py
```

---

## 6. Pembagian Tugas Tim & Alur Presentasi (5 Anggota)
Struktur 5 modul teknis pada proyek ini dipetakan secara **1-ke-1 (*one-to-one*)** kepada 5 anggota tim agar beban kerja merata dan setiap orang hanya perlu mendalami satu komponen inti saat sesi tanya jawab presentasi:

| Anggota & Peran | Tanggung Jawab Kode (`src/`) | Tanggung Jawab Laporan PDF | Fokus Pemaparan Saat Presentasi (Est. 2–3 Menit/Orang) |
| :--- | :--- | :--- | :--- |
| **Anggota 1**<br>*Data Engineer & Project Lead* | `src/config.py`, `src/preprocessing.py`, `requirements.txt` | **Bab 1** (Pendahuluan: Latar Belakang, Rumusan Masalah, Tujuan) & **Bab 3.1** (Audit Dataset & Preprocessing). | Membuka presentasi, menjelaskan masalah bisnis ritel, memaparkan hasil audit dataset Superstore (9.994 transaksi, rentang aktual 2014–2017 / 48 bulan, 17 sub-kategori, dan penanganan bulan penjualan `0`). |
| **Anggota 2**<br>*Time-Series Forecaster* | `src/forecasting.py` | **Bab 2.1–2.2** (Konsep Pemodelan & *Exponential Smoothing*), **Bab 3.2**, & **Bab 4.1** (Hasil Peramalan & Evaluasi Akurasi). | Menjelaskan konsep *Exponential Smoothing*, skema *train-test split* (36 vs 12 bulan), optimasi $\alpha$, alasan memakai RMSE/MAE/sMAPE (bukan MAPE), serta grafik proyeksi penjualan bulan ke-49. |
| **Anggota 3**<br>*Statistical & Weighting Analyst* | `src/correlation_weighting.py` | **Bab 2.3** (Analisis Korelasi Pearson & Pembobotan Objektif), **Bab 3.3**, & **Bab 4.2** (Hasil Korelasi & Bobot $W_j$). | Menjelaskan mengapa bobot kriteria tidak ditentukan secara subjektif, memaparkan koefisien korelasi Pearson ($r_j$) antar-kriteria terhadap target, serta cara menormalisasinya menjadi bobot objektif $\sum W_j = 1$. |
| **Anggota 4**<br>*Decision Modeling Specialist (SAW)* | `src/saw_ranking.py` | **Bab 2.4** (Teori SAW & Normalisasi *Benefit/Cost*), **Bab 3.4**, & **Bab 4.3** (Matriks Keputusan & Peringkat *Baseline*). | Menjelaskan perbedaan kriteria *Benefit* (C1–C3) vs *Cost* (C4), solusi matematis untuk nilai profit negatif, contoh perhitungan skor $V_i$, serta urutan peringkat *baseline* Top-5 dan Bottom-5 sub-kategori. |
| **Anggota 5**<br>*Simulation, QA & Integrator* | `src/simulation.py`, `main.py`, `tests/test_pipeline.py`, `README.md` | **Bab 4.4** (Hasil Simulasi Skenario A, B, C & Spearman $\rho$), **Bab 5** (Kesimpulan & Saran), Daftar Pustaka, kompilasi PDF & rilis GitHub. | Mendemokan hasil simulasi *what-if* (perubahan $\alpha$, pergeseran bobot kebijakan, intervensi diskon 25%), menampilkan grafik pergeseran peringkat, serta menutup presentasi dengan rekomendasi keputusan bisnis. |

---

## 7. Roadmap & Milestone Pengerjaan Paralel (5 Anggota)
1. **Fase 1 — Fondasi & Audit Data (Anggota 1 Memimpin, Semua Review):** Setup repositori GitHub, verifikasi `Dataset- Superstore (2015-2018).csv`, dan selesaikan `src/config.py` + `src/preprocessing.py` agar `data/processed/` dasar tersedia.
2. **Fase 2 — Pemodelan Inti Berurutan & Paralel:**
   * **Anggota 2** menyelesaikan `src/forecasting.py` dan menghasilkan `forecast_results.csv`.
   * **Anggota 3** dan **Anggota 4** menyusun kerangka fungsi `correlation_weighting.py` dan `saw_ranking.py` memakai *dummy schema* terlebih dahulu, lalu langsung menyambungkannya segera setelah `forecast_results.csv` siap.
3. **Fase 3 — Simulasi, Visualisasi & Integrasi (Anggota 5 Memimpin):** Menyatukan seluruh modul di `main.py`, menjalankan Skenario A, B, dan C di `src/simulation.py`, serta mengekspor seluruh grafik (300 DPI) dan tabel ke `outputs/`.
4. **Fase 4 — Pengujian & Review Silang (Seluruh Anggota):** Menjalankan `pytest` (`tests/test_pipeline.py`), saling memeriksa kode melalui *Pull Request* di GitHub, dan memverifikasi bahwa `python main.py` berjalan mulus di laptop seluruh anggota.
5. **Fase 5 — Penyusunan Laporan PDF & Gladi Resik Presentasi:** Menggabungkan draf Bab 1–5 dari masing-masing anggota ke dalam satu template PDF rapi, mengunggah ke OASE beserta link GitHub, dan melakukan latihan presentasi tim (10–15 menit total) beserta simulasi tanya jawab dosen.

---

## 8. Kerangka Laporan PDF (OASE)
* **Halaman Sampul** (Logo UNUD, Identitas MK, Nama & NIM 5 Anggota Tim).
* **Bab 1: Pendahuluan** — *(PIC: Anggota 1)*
* **Bab 2: Landasan Teori & Perhitungan Matematis** — *(PIC: Anggota 2, 3, 4 sesuai sub-bab metode masing-masing)*
* **Bab 3: Metodologi & Perancangan Model** — *(PIC: Anggota 1, 2, 3, 4 sesuai tahapan pipeline)*
* **Bab 4: Hasil Implementasi & Simulasi** — *(PIC: Anggota 2, 3, 4, 5)*
* **Bab 5: Penutup** — *(PIC: Anggota 5)*
* **Daftar Pustaka** (Format APA 7th Edition, menyertakan Irsyadi et al., 2026; Saputro & Wibisono, 2021; Boyko & Salabay, 2026; Doğan, 2025) — *(PIC: Anggota 5)*
* **Lampiran** (Tautan repositori GitHub, tabel pembagian kontribusi 5 anggota, dan cuplikan hasil eksekusi program).