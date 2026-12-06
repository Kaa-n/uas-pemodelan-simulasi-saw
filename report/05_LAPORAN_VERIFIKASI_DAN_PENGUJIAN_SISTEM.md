# Laporan Verifikasi Matematis, Pengujian Otomatis, dan Jaminan Mutu Sistem

**Dokumen Teknis:** Evaluasi Integrasi & Jaminan Mutu (`main.py` & `tests/test_pipeline.py`)  
**Acuan Kepatuhan:** `PLANNING.md`, `AGENTS.md`, dan `RULLES.md`

---

## 1. Ringkasan Eksekusi *End-to-End* dan Determinisme Sistem

Verifikasi sistem secara menyeluruh dilakukan dengan mengeksekusi titik masuk utama `main.py` pada lingkungan virtual Python `3.14.4` serta menjalankan dua *test runner* terpisah (`unittest` dan `pytest`). Hasil eksekusi terakhir menunjukkan bahwa keseluruhan alur kerja dari pembacaan data mentah hingga pembuatan grafik beresolusi 300 DPI selesai dengan **kode keluar `0` (sukses)** tanpa menghasilkan pengecualian (*exception*) maupun peringatan pembagian nol (`RuntimeWarning: divide by zero`).

Keluaran deterministik dari eksekusi `main.py` tercatat sebagai berikut:
1. **Tahap 0 (`src/preprocessing.py`):** `9.994` transaksi valid terproses menjadi matriks tepat **`17 Sub-Category × 48 bulan`** (`2014-01` s.d. `2017-12`) dengan **6 sub-kategori** terdeteksi memiliki bulan penjualan bernilai `0` (total `34` sel nol).
2. **Tahap 1 (`src/forecasting.py`):** Seleksi adaptif menghasilkan `9` model *Holt-Winters Seasonal*, `6` model *SES*, dan `2` model *Holt Linear*, dengan rata-rata **RMSE = `2.132,70`**, **MAE = `1.732,79`**, dan **sMAPE = `57,44%`**.
3. **Tahap 2 (`src/correlation_weighting.py`):** Pembobotan objektif terhadap `Total_Sales` menghasilkan jumlah bobot tepat **`1,0000`** (`0,4029 + 0,2375 + 0,1249 + 0,2347`), korelasi antar-kriteria maksimum **`0,7770`**, dan seluruh **VIF $\le 3,0647$**.
4. **Tahap 3 (`src/saw_ranking.py`):** Pergeseran linier otomatis diterapkan pada kriteria `Profit_Margin` ($\min = -0{,}0856 < 0$), menghasilkan peringkat teratas `Binders` (`0,6761`), `Paper` (`0,6413`), dan `Accessories` (`0,6235`). Uji pembanding *Equal Weights* mencatat **Spearman $\rho = 0{,}9216$** dan **Kendall $\tau = 0{,}7941$** (*Top-5 Overlap* = `3/5`).
5. **Tahap 4 (`src/simulation.py`):** Sembilan variasi skenario simulasi menghasilkan rentang stabilitas $\rho \in [0{,}7353;\ 0{,}9779]$ beserta ekspor `4` tabel simulasi dan `8` berkas visualisasi PNG beresolusi `300 DPI`.

---

## 2. Hasil Pengujian Unit Otomatis (`tests/test_pipeline.py`)

Suite pengujian mencakup **12 kasus uji otomatis** yang terbagi ke dalam 5 kelas uji untuk memvalidasi kontrak data, penanganan *edge cases*, sifat matematis, serta keberadaan artefak keluaran lintas seluruh 5 modul. Ringkasan hasil eksekusi aktual pada `python -m unittest discover -s tests -v` (**`12` tests `OK` dalam `0,290` detik**) dan `pytest -v` (**`12 passed` dalam `2,41` detik**) dirangkum pada **Tabel 1**.

**Tabel 1.** Matriks Cakupan dan Hasil Pengujian Unit Otomatis (`tests/test_pipeline.py`)

| Kelas Uji | Nama Kasus Uji | Aspek Teknis & Matematis yang Diverifikasi | Status (`unittest` / `pytest`) |
| :--- | :--- | :--- | :---: |
| `TestPreprocessing` | `test_load_and_clean_data_real` | Validasi `9.994` baris transaksi mentah, `17` sub-kategori unik, serta rentang `YearMonth` `2014-01` s.d. `2017-12`. | `ok` / `PASSED` |
| `TestPreprocessing` | `test_monthly_matrix_and_validation_17x48` | Kelengkapan matriks `(17, 48)`, tepat `6` sub-kategori berbulan nol, serta skema `4` baris statistik deskriptif & deteksi *outlier* IQR. | `ok` / `PASSED` |
| `TestPreprocessing` | `test_validate_completeness_rejects_incomplete_matrix` | Penegakan *fail-fast* (`ValueError`) apabila matriks tidak memiliki `48` bulan kontinyu. | `ok` / `PASSED` |
| `TestForecasting` | `test_compute_metrics_zero_actual_safe` | Keamanan metrik `MAE`, `RMSE`, dan `sMAPE` terhadap nilai `actual == 0` dan `predicted == 0` tanpa `NaN`/`inf`. | `ok` / `PASSED` |
| `TestForecasting` | `test_single_exponential_smoothing_zero_init` | Verifikasi aturan inisialisasi $F_1$ menggunakan rata-rata 3 periode awal (`100,0`) saat $A_1 = 0$. | `ok` / `PASSED` |
| `TestForecasting` | `test_fit_best_exponential_smoothing_seasonal_series` | Pengujian seleksi model terbaik pada deret musiman 48 periode dan kelengkapan kolom `SES_RMSE` serta `Holt_Winters_RMSE`. | `ok` / `PASSED` |
| `TestCorrelationWeighting` | `test_weights_sum_to_one_and_positive` | Syarat $\left|\sum W_j - 1{,}0\right| < 10^{-6}$, seluruh $W_j > 0$, serta ketersediaan kolom Pearson dan Spearman. | `ok` / `PASSED` |
| `TestCorrelationWeighting` | `test_inter_criteria_correlation_and_multicollinearity` | Simetri matriks korelasi $5 \times 5$ (diagonal `1,0`), deteksi multikolinearitas ($\ge 0{,}85$), dan perhitungan VIF. | `ok` / `PASSED` |
| `TestSawRanking` | `test_saw_negative_benefit_and_zero_cost_edge_cases` | Penanganan nilai negatif kriteria *Benefit* (`Profit_Margin = -0,10`) dan nilai `0,0` pada kriteria *Cost* (`Avg_Discount = 0,00`), menjamin seluruh $R_{ij} \in [0, 1]$. | `ok` / `PASSED` |
| `TestSawRanking` | `test_compare_correlation_vs_equal_weights` | Validitas nilai `spearman_rho` pada $[-1, 1]$ dan `top5_overlap` antara bobot korelasi dan *equal weights*. | `ok` / `PASSED` |
| `TestSimulationAndOutputs` | `test_discount_intervention_and_weight_shift` | Verifikasi Skenario B (`4` sub-skenario) dan Skenario C1/C2: diskon target turun `25%`, skor target meningkat, dan entitas non-target tidak berubah diskonnya. | `ok` / `PASSED` |
| `TestSimulationAndOutputs` | `test_generated_pipeline_outputs_exist` | Verifikasi eksistensi dan ukuran $> 0$ byte untuk seluruh `5` berkas `data/processed/`, `13` tabel `outputs/tables/`, dan `8` grafik `outputs/figures/`. | `ok` / `PASSED` |

---

## 3. Audit Kepatuhan Terhadap Spesifikasi Proyek (`RULLES.md` & `AGENTS.md`)

Pemeriksaan kesesuaian antara implementasi sistem dan seluruh aturan ketat proyek dirangkum pada **Tabel 2**.

**Tabel 2.** Daftar Periksa Kepatuhan Metodologis dan Rekayasa Perangkat Lunak

| Kategori Aturan | Ketentuan Wajib (`RULLES.md` / `AGENTS.md`) | Bukti Implementasi Terverifikasi | Status |
| :--- | :--- | :--- | :---: |
| **Integritas Data** | File mentah bersifat *read-only*, rentang aktual 2014–2017 (`48` bulan), `encoding="latin1"` dengan *fallback*. | `load_and_clean_data()` di `src/preprocessing.py` membaca secara *read-only* dengan `try/except UnicodeDecodeError`. | Terpenuhi |
| **Tanpa *Data Leakage*** | Evaluasi peramalan melatih 36 bulan (`2014-01`–`2016-12`) dan menguji 12 bulan (`2017-01`–`2017-12`). | `TEST_HORIZON_MONTHS = 12` di `src/config.py`; `fit_best_exponential_smoothing()` memisahkan `y[:-12]` dan `y[-12:]`. | Terpenuhi |
| **Larangan MAPE Standar** | Wajib menggunakan RMSE, MAE, dan sMAPE dengan $\epsilon = 10^{-9}$. | `compute_metrics()` memakai `SMAPE_EPSILON = 1e-9` dan tidak mengimplementasikan MAPE standar. | Terpenuhi |
| **Validasi Bobot SAW** | $\left|\sum W_j - 1{,}0\right| < 10^{-6}$ dan $W_j > 0$ terhadap target `Total_Sales`. | Penyesuaian pembulatan dan *runtime assertion* pada `compute_correlation_weights()` ($\sum W_j = 1{,}0000$). | Terpenuhi |
| **Normalisasi Aman SAW** | Pergeseran linier untuk *Benefit* negatif, *Min-Max* terbalik untuk *Cost* nol, $R_{ij} \in [0, 1]$. | Diimplementasikan dan divalidasi secara ketat di `run_saw()` pada `src/saw_ranking.py`. | Terpenuhi |
| **Manajemen Jalur Berkas** | Dilarang *hardcoding path*; wajib memakai `pathlib.Path` di `src/config.py`. | Seluruh modul mengimpor konstanta `Path` dari `src/config.py`. | Terpenuhi |
| **Standar Visualisasi** | Format `.png` minimal `300 DPI`, label lengkap dengan satuan, palet ramah cetak. | `FIGURE_DPI = 300` pada seluruh `8` berkas grafik di `outputs/figures/`. | Terpenuhi |

---

## 4. Inventaris Lengkap Artefak Keluaran Terverifikasi

Seluruh berkas keluaran yang dihasilkan oleh eksekusi `main.py` telah diperiksa keberadaan serta ukurannya dan siap dijadikan lampiran maupun bahan presentasi (**Tabel 3**).

**Tabel 3.** Daftar Lengkap Artefak Keluaran pada `data/processed/`, `outputs/tables/`, dan `outputs/figures/`

| Direktori | Nama Berkas | Ukuran (Byte) | Deskripsi Singkat |
| :--- | :--- | ---: | :--- |
| `data/processed/` | `monthly_sales_by_subcategory.csv` | 8.334 | Matriks deret waktu penjualan bulanan $17 \times 48$. |
| `data/processed/` | `subcategory_summary_features.csv` | 2.143 | Tabel fitur agregat per `Sub-Category` (presisi penuh). |
| `data/processed/` | `forecast_results.csv` | 1.539 | Hasil model terbaik, metrik akurasi, dan proyeksi bulan ke-49. |
| `data/processed/` | `correlation_weights.csv` | 414 | Koefisien Pearson, Spearman, dan bobot objektif $W_j$. |
| `data/processed/` | `saw_ranking_baseline.csv` | 1.372 | Matriks ternormalisasi $R_{ij}$, skor $V_i$, dan peringkat SAW. |
| `outputs/tables/` | `00_descriptive_statistics.csv` | 342 | Statistik deskriptif `Sales`, `Quantity`, `Discount`, `Profit`. |
| `outputs/tables/` | `00_outlier_detection.csv` | 317 | Audit deteksi *outlier* metode IQR ($N = 9.994$). |
| `outputs/tables/` | `00_subcategory_summary.csv` | 1.203 | Ringkasan fitur 17 sub-kategori siap cetak (persentase/2 desimal). |
| `outputs/tables/` | `01_forecast_results.csv` | 1.539 | Perbandingan RMSE 3 kandidat model dan proyeksi 2018-01. |
| `outputs/tables/` | `02_correlation_weights.csv` | 414 | Tabel bobot objektif dan uji korelasi Pearson vs. Spearman. |
| `outputs/tables/` | `02b_inter_criteria_correlation.csv` | 309 | Matriks korelasi $5 \times 5$ antar-kriteria dan `Total_Sales`. |
| `outputs/tables/` | `02c_multicollinearity_vif.csv` | 104 | Nilai *Variance Inflation Factor* (VIF) keempat kriteria. |
| `outputs/tables/` | `03_saw_ranking_baseline.csv` | 1.372 | Peringkat *baseline* 17 sub-kategori metode SAW. |
| `outputs/tables/` | `03b_saw_correlation_vs_equal_weights.csv` | 784 | Komparasi bobot korelasi objektif vs. *Equal Weights* ($0{,}25$). |
| `outputs/tables/` | `04_sim_alpha_sensitivity.csv` | 1.099 | Hasil Skenario A: sensitivitas $\alpha \in \{0{,}2; 0{,}5; 0{,}8\}$. |
| `outputs/tables/` | `05_sim_weight_sensitivity.csv` | 1.467 | Hasil Skenario B: pergeseran bobot $\pm 15\%$ dan mode kebijakan. |
| `outputs/tables/` | `06_sim_discount_intervention.csv` | 1.510 | Hasil Skenario C1 & C2: pengurangan diskon $25\%$. |
| `outputs/tables/` | `07_sim_summary_spearman.csv` | 752 | Rekapitulasi korelasi Spearman ($\rho$) seluruh 9 variasi simulasi. |
| `outputs/figures/` | `01_historical_sales_top4.png` | 471.104 | Grafik tren penjualan 48 bulan Top-4 prioritas (300 DPI). |
| `outputs/figures/` | `01b_forecast_actual_vs_predicted.png` | 703.567 | Grafik evaluasi *out-of-sample* 36/12 bulan & proyeksi (300 DPI). |
| `outputs/figures/` | `02_correlation_weights.png` | 136.765 | Grafik batang bobot objektif $W_j$ (300 DPI). |
| `outputs/figures/` | `02b_correlation_heatmap.png` | 220.291 | *Heatmap* korelasi antar-kriteria dan target (300 DPI). |
| `outputs/figures/` | `03_saw_final_ranking.png` | 256.730 | Grafik peringkat *baseline* 17 sub-kategori SAW (300 DPI). |
| `outputs/figures/` | `03b_saw_correlation_vs_equal.png` | 218.310 | Grafik validasi bobot korelasi vs. *Equal Weights* (300 DPI). |
| `outputs/figures/` | `04_sensitivity_simulation.png` | 153.841 | Grafik sensitivitas skor SAW Skenario B pada Top-8 (300 DPI). |
| `outputs/figures/` | `05_discount_intervention_simulation.png` | 239.663 | Grafik perubahan skor & peringkat Skenario C (300 DPI). |
