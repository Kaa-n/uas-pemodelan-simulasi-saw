# HANDOVER_ANGGOTA.md — Paket Pembagian Kerja, Presentasi & Tanya Jawab (5 Anggota)

Dokumen ini merupakan panduan praktis bagi ke-5 anggota tim untuk memahami **berkas kode masing-masing**, **bagian laporan `report/LAPORAN_UAS.md`**, **angka kunci yang wajib dihafalkan**, serta **poin presentasi & antisipasi pertanyaan dosen pengampu (I Gede Surya Rahayuda, M.Kom.)** untuk durasi presentasi total **10–15 menit (2–3 menit per anggota)**.

---

## Ringkasan Alur Besar Proyek (*Elevator Pitch* Bersama)
> *"Proyek ini membangun sistem pendukung keputusan prioritas produk ritel berbasis **model hybrid 3 tahap**: **(1) Exponential Smoothing** untuk meramalkan penjualan periode ke-49, **(2) Analisis Korelasi Pearson** untuk menentukan bobot kriteria secara objektif ($\sum W_j = 1$), dan **(3) Simple Additive Weighting (SAW)** untuk memeringkatkan 17 Sub-Category produk, yang diuji ketahanannya lewat **Simulasi What-If**."*

---

## Anggota 1 — *Data Engineer & Project Lead*
* **Cabang Git:** `feat/preprocessing`
* **File Kode yang Dikuasai:**
  * [src/config.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/src/config.py) — sentralisasi seluruh jalur berbasis `pathlib.Path` dan parameter global.
  * [src/preprocessing.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/src/preprocessing.py) — `load_and_clean_data`, `compute_descriptive_statistics`, `detect_transaction_outliers`, `build_monthly_sales_matrix`, `build_entity_summary`, `validate_completeness`.
  * [requirements.txt](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/requirements.txt)
* **Bagian Laporan (`report/LAPORAN_UAS.md`):**
  * **Bab 1 (Pendahuluan):** Latar Belakang, Rumusan Masalah, Tujuan, Ruang Lingkup & Audit Data.
  * **Bab 3.1 (Metodologi Audit Data & Preprocessing):** Tabel 3.1 & Tabel 3.2.
* **Output Utama yang Dihasilkan:**
  * `data/processed/monthly_sales_by_subcategory.csv` & `data/processed/subcategory_summary_features.csv`
  * `outputs/tables/00_descriptive_statistics.csv`, `00_outlier_detection.csv`, `00_subcategory_summary.csv`
* **Angka Kunci yang Wajib Dikuasai:**
  * Dataset mentah: **9.994 baris transaksi**, **21 kolom**, **0 missing values**, **0 duplikat persis**, dibaca *read-only* dengan `encoding="latin1"`.
  * **Temuan Audit Kritis:** Meski nama file `(2015-2018)`, rentang aktual `Order Date` adalah **3 Januari 2014 – 30 Desember 2017 (48 bulan penuh)**.
  * Matriks deret waktu: **17 `Sub-Category` × 48 bulan** (`2014-01` s.d. `2017-12`).
  * **6 sub-kategori memiliki bulan penjualan 0**: *Copiers* (16 bulan), *Machines* (9), *Supplies* (4), *Bookcases* (2), *Envelopes* (2), *Fasteners* (1).
  * Statistik deskriptif: rata-rata `Sales` **229,86 USD** (maks `22.638,48`), rata-rata `Profit` **28,66 USD** (min `-6.599,98`), rata-rata `Discount` **16%**.
  * Outlier IQR `Profit`: **1.881 transaksi (18,82%)** — **tidak dihapus** karena merepresentasikan transaksi B2B besar & rugi diskon tinggi yang valid.
* **Poin Presentasi (Est. 2,5 Menit):**
  1. Membuka presentasi, memperkenalkan tim dan judul proyek.
  2. Menjelaskan masalah bisnis ritel (prioritas stok statis & bobot subjektif).
  3. Memaparkan hasil audit dataset Superstore (9.994 baris, koreksi periode aktual 2014–2017) dan cara `validate_completeness()` menjamin matriks $17 \times 48$ utuh sebelum masuk ke tahap peramalan.
* **Antisipasi Pertanyaan Dosen:**
  * *Tanya:* "Kenapa outlier Profit (18,82%) tidak dibuang saat preprocessing?"
  * *Jawab:* "Dalam data ritel, transaksi bernilai ekstrem seperti pembelian *Copiers* seharga \$17.499 atau rugi besar akibat diskon 80% pada *Tables* bukan noise sensor, melainkan sinyal bisnis nyata yang menentukan total omzet dan margin."

---

## Anggota 2 — *Time-Series Forecaster*
* **Cabang Git:** `feat/forecasting`
* **File Kode yang Dikuasai:**
  * [src/forecasting.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/src/forecasting.py) — `compute_metrics`, `single_exponential_smoothing`, `fit_best_exponential_smoothing`, `plot_forecast_comparison`, `run_forecasting`.
* **Bagian Laporan (`report/LAPORAN_UAS.md`):**
  * **Bab 2.1–2.2 (Landasan Teori Pemodelan, Exponential Smoothing & Metrik Evaluasi).**
  * **Bab 3.2 (Skema Train-Test Split 36/12 Bulan).**
  * **Bab 4.1 (Hasil Peramalan & Evaluasi Akurasi):** Tabel 4.1, Gambar 4.1 & 4.2.
* **Output Utama yang Dihasilkan:**
  * `data/processed/forecast_results.csv` & `outputs/tables/01_forecast_results.csv`
  * `outputs/figures/01b_forecast_actual_vs_predicted.png`
* **Angka Kunci yang Wajib Dikuasai:**
  * **Tanpa Data Leakage:** Latih pada **36 bulan pertama** (`2014-01`–`2016-12`), uji pada **12 bulan terakhir** (`2017-01`–`2017-12`), baru latih ulang 48 bulan untuk memproyeksikan bulan ke-49 (`2018-01`).
  * **Sebaran Model Terbaik (berbasis RMSE uji terendah):** **9 Holt-Winters Seasonal**, **6 SES** ($\alpha \in \{0{,}1\dots0{,}9\}$), **2 Holt Linear**.
  * **Rata-rata Akurasi Uji (17 Sub-Category):** RMSE = **2.132,70 USD**, MAE = **1.732,79 USD**, sMAPE = **57,44%**.
  * sMAPE terbaik: **Paper (18,12%)** dan **Accessories (30,38%)**; proyeksi `Forecast_Sales` tertinggi: **Binders (7.035,11 USD)**, **Tables (5.999,60 USD)**, **Phones (5.334,40 USD)**.
  * Penjaga nol: sMAPE memakai $\epsilon = 10^{-9}$; jika $A_1 = 0$ pada SES (*Copiers, Machines, Supplies*), inisialisasi $F_1$ memakai rata-rata 3 bulan pertama.
* **Poin Presentasi (Est. 2,5 Menit):**
  1. Menjelaskan mengapa MAPE standar gagal pada 6 sub-kategori berbulan nol dan mengapa sMAPE + RMSE/MAE digunakan.
  2. Menunjukkan skema evaluasi jujur 36/12 bulan serta perbandingan SES vs Holt Linear vs Holt-Winters.
  3. Menjelaskan Gambar `01b_forecast_actual_vs_predicted.png` (menunjukkan bagaimana Holt-Winters menangkap puncak musiman kuartal IV).
* **Antisipasi Pertanyaan Dosen:**
  * *Tanya:* "Kenapa tidak pakai satu model saja atau algoritma LSTM/XGBoost?"
  * *Jawab:* "Dengan hanya 48 titik data bulanan per kategori, model *deep learning* rentan *overfitting* dan bersifat *black-box*. Keluarga *Exponential Smoothing* transparan secara matematis, dan seleksi adaptif per sub-kategori memilih *Holt-Winters* untuk produk bermusiman serta *SES/Holt* untuk pola datar/intermiten."

---

## Anggota 3 — *Statistical & Weighting Analyst*
* **Cabang Git:** `feat/correlation-weighting`
* **File Kode yang Dikuasai:**
  * [src/correlation_weighting.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/src/correlation_weighting.py) — `compute_correlation_weights`, `compute_inter_criteria_correlation`, `check_multicollinearity`, `plot_correlation_heatmap`.
* **Bagian Laporan (`report/LAPORAN_UAS.md`):**
  * **Bab 2.3 (Analisis Korelasi Pearson, Spearman & Multikolinearitas).**
  * **Bab 3.3 (Desain Target Korelasi `Total_Sales` & 4 Kriteria).**
  * **Bab 4.2 (Hasil Bobot Objektif & VIF):** Tabel 4.2, Tabel 4.3, Gambar 4.3 & 4.4.
* **Output Utama yang Dihasilkan:**
  * `data/processed/correlation_weights.csv` & `outputs/tables/02_correlation_weights.csv`
  * `outputs/tables/02b_inter_criteria_correlation.csv`, `02c_multicollinearity_vif.csv`
  * `outputs/figures/02_correlation_weights.png`, `02b_correlation_heatmap.png`
* **Angka Kunci yang Wajib Dikuasai:**
  * Target korelasi: `Total_Sales` (menghindari *circularity* langsung dengan kriteria).
  * **Hasil Korelasi & Bobot ($W_j$):**
    * C1 `Forecast_Sales` (Benefit): $r = +0{,}8241$ ($p = 0{,}0000$), $\rho = +0{,}8995$ $\rightarrow$ **$W_1 = 0{,}4029$ (40,29%)**
    * C2 `Profit_Margin` (Benefit): $r = -0{,}4859$ ($p = 0{,}0480$), $\rho = -0{,}5784$ $\rightarrow$ **$W_2 = 0{,}2375$ (23,75%)**
    * C4 `Avg_Discount` (Cost): $r = +0{,}4801$ ($p = 0{,}0511$), $\rho = +0{,}5074$ $\rightarrow$ **$W_4 = 0{,}2347$ (23,47%)**
    * C3 `Total_Quantity` (Benefit): $r = +0{,}2554$ ($p = 0{,}3224$), $\rho = +0{,}2426$ $\rightarrow$ **$W_3 = 0{,}1249$ (12,49%)**
    * Total $\sum |r_j| = 2{,}0455$; Total $\sum W_j = \mathbf{1{,}0000}$ tepat.
  * **Uji Multikolinearitas:** $\max |r|$ antar-kriteria = **$0{,}7770$** (`Forecast_Sales` vs `Avg_Discount`), seluruh **VIF $\le 3{,}0647$** (`3,0647`, `1,6544`, `1,1954`, `2,6066`) $\rightarrow$ bebas multikolinearitas berat.
* **Poin Presentasi (Est. 2,5 Menit):**
  1. Menjelaskan mengapa bobot ditentukan secara objektif dari data, bukan tebakan subjektif.
  2. Menjelaskan penggunaan nilai absolut $|r_j|$ agar korelasi negatif signifikan (seperti `Profit_Margin` $r = -0{,}4859$) tetap mendapat bobot proporsional.
  3. Memaparkan kesesuaian arah Pearson vs Spearman serta heatmap & VIF untuk membuktikan tidak ada kriteria yang redundan ekstrem.
* **Antisipasi Pertanyaan Dosen:**
  * *Tanya:* "Kenapa korelasi `Profit_Margin` terhadap `Total_Sales` justru negatif ($-0{,}4859$), tetapi tetap dijadikan bobot?"
  * *Jawab:* "Nilai korelasi negatif menunjukkan sinyal bisnis nyata bahwa produk beromzet besar di Superstore (seperti *Tables* dan *Chairs*) justru sering memiliki margin tipis/negatif akibat diskon besar. Dengan mengambil $|r_j|$, metode memastikan kriteria profitabilitas tersebut tetap memiliki bobot kuat ($23{,}75\%$) dalam menilai kesehatan produk di SAW."

---

## Anggota 4 — *Decision Modeling Specialist (SAW)*
* **Cabang Git:** `feat/saw-ranking`
* **File Kode yang Dikuasai:**
  * [src/saw_ranking.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/src/saw_ranking.py) — `run_saw`, `compute_saw_ranking`, `compare_correlation_vs_equal_weights`.
* **Bagian Laporan (`report/LAPORAN_UAS.md`):**
  * **Bab 2.4 (Teori SAW & Penanganan Edge Cases).**
  * **Bab 3.4 (Matriks Keputusan & Pergeseran Linier).**
  * **Bab 4.3 (Peringkat Baseline & Validasi Equal Weights):** Tabel 4.4, Gambar 4.5 & 4.6.
* **Output Utama yang Dihasilkan:**
  * `data/processed/saw_ranking_baseline.csv` & `outputs/tables/03_saw_ranking_baseline.csv`
  * `outputs/tables/03b_saw_correlation_vs_equal_weights.csv`
  * `outputs/figures/03_saw_final_ranking.png`, `03b_saw_correlation_vs_equal.png`
* **Angka Kunci yang Wajib Dikuasai:**
  * **Edge Case Negatif:** `Profit_Margin` memiliki minimum **$-0{,}0856$** (*Tables*), diikuti *Bookcases* ($-0{,}0302$) dan *Supplies* ($-0{,}0255$). Diterapkan pergeseran linier $X' = X - (-0{,}0856) + 10^{-9}$ sehingga seluruh $R_{ij} \in [0, 1]$ (*Tables* $R_{C2}=0{,}0000$, *Labels* $R_{C2}=1{,}0000$).
  * **Top-5 Prioritas Baseline:** #1 **Binders** ($0{,}6761$), #2 **Paper** ($0{,}6413$), #3 **Accessories** ($0{,}6235$), #4 **Copiers** ($0{,}5858$), #5 **Phones** ($0{,}5774$).
  * **Bottom-3 Baseline:** #15 **Supplies** ($0{,}3644$), #16 **Machines** ($0{,}3617$), #17 **Bookcases** ($0{,}3105$). (*Tables* di #11 dengan $0{,}4312$ karena proyeksi penjualannya besar).
  * **Validasi vs Equal Weights ($0{,}25$):** Spearman $\rho = \mathbf{0{,}9216}$, Kendall $\tau = \mathbf{0{,}7941}$, Top-5 Overlap = **3/5** (*Binders, Paper, Accessories* stabil di 3 besar).
* **Poin Presentasi (Est. 2,5 Menit):**
  1. Menjelaskan perbedaan normalisasi *Benefit* (C1–C3) dan *Cost* (C4).
  2. Mendemonstrasikan solusi matematis pergeseran linier saat menghadapi `Profit_Margin` negatif pada *Tables, Bookcases, Supplies*.
  3. Memaparkan Top-5 vs Bottom-3 pada Gambar `03_saw_final_ranking.png` serta hasil uji pembanding *Equal Weights* pada Gambar `03b_saw_correlation_vs_equal.png`.
* **Antisipasi Pertanyaan Dosen:**
  * *Tanya:* "Apa jadinya jika pergeseran linier tidak dipakai pada Profit Margin negatif?"
  * *Jawab:* "Rasio $X_{ij}/\max(X_j)$ akan menghasilkan $R_{ij}$ negatif, yang bisa bertentangan dengan skala bobot $[0,1]$ dan bahkan meniadakan kontribusi kriteria lain secara tidak proporsional. Pergeseran linier menjaga skala rasio tetap berada di $[0,1]$ tanpa mengubah urutan jarak antar-alternatif."

---

## Anggota 5 — *Simulation, QA & Integrator*
* **Cabang Git:** `feat/simulation-qa`
* **File Kode yang Dikuasai:**
  * [src/simulation.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/src/simulation.py) — `run_alpha_sensitivity`, `run_weight_sensitivity`, `run_discount_intervention_simulation`, `generate_visualizations`, `run_simulations`.
  * [main.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/main.py), [tests/test_pipeline.py](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/tests/test_pipeline.py), [README.md](file:///d:/Documents/GitHub/uas-pemodelan-simulasi-saw/README.md).
* **Bagian Laporan (`report/LAPORAN_UAS.md`):**
  * **Bab 3.5 & Bab 4.4 (Simulasi Skenario A, B, C & Spearman $\rho$):** Tabel 4.5, Tabel 4.6, Gambar 4.7 & 4.8.
  * **Bab 5 (Kesimpulan, Rekomendasi Bisnis, Saran), Daftar Pustaka & Lampiran.**
* **Output Utama yang Dihasilkan:**
  * `outputs/tables/04_sim_alpha_sensitivity.csv`, `05_sim_weight_sensitivity.csv`, `06_sim_discount_intervention.csv`, `07_sim_summary_spearman.csv`
  * `outputs/figures/01_historical_sales_top4.png`, `04_sensitivity_simulation.png`, `05_discount_intervention_simulation.png`
* **Angka Kunci yang Wajib Dikuasai:**
  * **Skenario A (Variasi $\alpha$):** $\alpha=0{,}2 \rightarrow \rho=0{,}8701$; $\alpha=0{,}5 \rightarrow \rho=0{,}8456$; $\alpha=0{,}8 \rightarrow \rho=0{,}7990$. (Semakin tinggi $\alpha$, semakin sensitif terhadap fluktuasi akhir tahun).
  * **Skenario B (Pergeseran Bobot $\pm 15\%$ & Mode Kebijakan):** Boost $+15\%$ ($\rho=0{,}7353$, Top-1 tetap *Binders*); Reduce $-15\%$ ($\rho=0{,}8701$, Top-1 jadi *Paper*); Ekspansi Volume ($\rho=0{,}8554$, Top-5 Overlap 4/5); Efisiensi Margin ($\rho=0{,}8627$, Top-1 *Paper*).
  * **Skenario C (Intervensi Diskon $-25\%$ pada *Tables, Bookcases, Supplies*):**
    * Stabilitas global terjaga sangat tinggi: $\rho = \mathbf{0{,}9779}$ (C1) dan $\rho = \mathbf{0{,}9755}$ (C2), Top-5 Overlap **5/5**.
    * **Tables:** Diskon turun $26{,}13\% \rightarrow 19{,}60\%$, Margin berbalik dari **$-8{,}56\%$ ke $+0{,}26\%$** (C2), peringkat naik **#11 $\rightarrow$ #8 (+3 posisi)**.
    * **Bookcases:** Diskon turun $21{,}11\% \rightarrow 15{,}84\%$, Margin berbalik dari **$-3{,}02\%$ ke $+3{,}44\%$** (C2).
    * **Supplies:** Diskon turun $7{,}68\% \rightarrow 5{,}76\%$, Margin membaik dari $-2{,}55\%$ ke $-0{,}46\%$, peringkat naik **#15 $\rightarrow$ #13 (+2 posisi)**.
  * **QA & Test:** **12/12 unit test** lulus (`python -m unittest discover -s tests -v` dan `pytest -v`).
* **Poin Presentasi (Est. 3 Menit):**
  1. Menjelaskan integrasi *end-to-end* pada `main.py` dan kelulusan 12 *unit test* sebagai jaminan reproduksibilitas.
  2. Memaparkan stabilitas peringkat pada Skenario A dan pergeseran kepemimpinan (*Binders* vs *Paper*) pada Skenario B.
  3. Menutup presentasi dengan sorotan utama Skenario C: pemangkasan diskon 25% mengubah *Tables* dan *Bookcases* dari merugi menjadi positif tanpa mengganggu Top-5 prioritas.
* **Antisipasi Pertanyaan Dosen:**
  * *Tanya:* "Pada Skenario C2, mengapa skor SAW *Supplies* (`0.3624`) sedikit lebih rendah daripada C1 (`0.3893`) padahal marginnya membaik dari `-2.55%` ke `-0.46%`?"
  * *Jawab:* "Karena pada skenario C2, *Tables* dan *Bookcases* sudah berbalik menjadi margin positif sehingga nilai minimum `Profit_Margin` di seluruh 17 kategori bergeser dari *Tables* (`-0.0856`) menjadi *Supplies* (`-0.0046`). Akibatnya nilai ternormalisasi $R_{C2}$ milik *Supplies* menjadi `0.0000` (titik nol baru), meskipun peringkatnya tetap naik +2 posisi dari #15 ke #13."

---

## Checklist Persiapan Sebelum Upload ke OASE & Presentasi
1. [ ] Isi Nama Lengkap dan NIM masing-masing anggota di halaman sampul `report/LAPORAN_UAS.md`.
2. [ ] Lengkapi detail nama jurnal/DOI pada Daftar Pustaka jika diperlukan dosen.
3. [ ] Ekspor `report/LAPORAN_UAS.md` ke format `.pdf` (pastikan seluruh gambar dari `outputs/figures/` ikut ter-render dengan rapi).
4. [ ] Pastikan seluruh 5 anggota melakukan *commit* pada cabang Git masing-masing (`feat/*`) dan digabung via Pull Request ke `main`.
5. [ ] Uji `python main.py` dan `pytest -v` sekali lagi setelah penggabungan final.
