# AGENTS.md — Panduan Orkestrasi

---

## 1. Konteks Sistem & Mental Model
* **Bukan Proyek *Black-Box Machine Learning*:** Proyek ini adalah tugas mata kuliah **Pemodelan dan Simulasi**. Setiap agen wajib memprioritaskan **transparansi matematis**, **keterbacaan langkah perhitungan**, dan **kemampuan simulasi skenario (*what-if*)** dibandingkan sekadar mengejar skor akurasi dengan algoritma kompleks di luar ketentuan soal.
* **Sumber Kebenaran Tunggal (*Single Source of Truth*):**
  * Arsitektur, pembagian 5 peran tim, dan tujuan proyek mengacu pada `PLANNING.md`.
  * Batasan teknis, rumus matematis, standar Git 5 kontributor, dan larangan keras mengacu pada `RULLES.md`.
* **Dataset Utama:** `data/raw/Dataset- Superstore (2015-2018).csv` (9.994 baris, 17 `Sub-Category`, periode aktual `Order Date` 2014–2017).

---

## 2. Pembagian 5 Peran



### Data Engineer Agent *(Pendamping Anggota 1)*
* **Cakupan File:** `src/config.py`, `src/preprocessing.py`, `requirements.txt`
* **Tanggung Jawab:**
  * Menetapkan konfigurasi terpusat berbasis `pathlib.Path` dan parameter global di `src/config.py`.
  * Membaca file CSV mentah tanpa memodifikasinya.
  * Memvalidasi keberadaan kolom wajib: `Order Date`, `Sub-Category`, `Sales`, `Quantity`, `Discount`, `Profit`.
  * Melakukan agregasi `Sales` per bulan (`YYYY-MM`) untuk seluruh 17 `Sub-Category` dan memastikan deret waktu memiliki tepat **48 baris bulan** (`2014-01` s.d. `2017-12`) dengan pengisian `0.0` pada bulan kosong.
  * Menghasilkan tabel fitur agregat per `Sub-Category` (`Total_Sales`, `Total_Profit`, `Profit_Margin`, `Total_Quantity`, `Avg_Discount`).
* **Output Kontrak:** Menyimpan `monthly_sales_by_subcategory.csv` dan `subcategory_summary_features.csv` ke `data/processed/`.

### Forecasting & Time-Series Agent *(Pendamping Anggota 2)*
* **Cakupan File:** `src/forecasting.py`
* **Tanggung Jawab:**
  * Mengimplementasikan *Single Exponential Smoothing* (SES) dan/atau *Holt-Winters* menggunakan `statsmodels.tsa.holtwinters` (atau implementasi rekursif eksplisit agar mudah dijelaskan saat presentasi).
  * Melakukan evaluasi *out-of-sample* (36 bulan *train*, 12 bulan *test*) dengan metrik **RMSE**, **MAE**, dan **sMAPE**.
  * Melakukan *grid search* parameter $\alpha \in \{0.1, 0.2, \dots, 0.9\}$ untuk menemukan parameter optimal per sub-kategori.
  * Menghasilkan nilai proyeksi penjualan periode berikutnya (`Forecast_Sales`) menggunakan seluruh 48 bulan data dengan parameter optimal.
* **Output Kontrak:** Menyimpan `forecast_results.csv` berisi kolom `Sub-Category`, `Best_Alpha`, `RMSE`, `MAE`, `sMAPE`, `Forecast_Sales`.

### Statistical Correlation & Weighting Agent *(Pendamping Anggota 3)*
* **Cakupan File:** `src/correlation_weighting.py`
* **Tanggung Jawab:**
  * Menggabungkan `subcategory_summary_features.csv` dan `forecast_results.csv` berdasarkan kunci `Sub-Category`.
  * Menghitung koefisien korelasi Pearson ($r_j$) dan nilai $p$-value untuk setiap kriteria (`Forecast_Sales`, `Profit_Margin`, `Total_Quantity`, `Avg_Discount`) terhadap variabel target `Total_Sales`.
  * Menormalisasi nilai absolut korelasi menjadi bobot objektif $W_j$ sehingga $\sum W_j = 1.0$.
  * Menyediakan fungsi pembantu untuk mengekspor matriks korelasi guna divisualisasikan sebagai *heatmap* di laporan.
* **Output Kontrak:** Menyimpan `correlation_weights.csv` berisi kolom `Criterion`, `Type`, `Pearson_r`, `P_Value`, `Abs_r`, `Weight`.

### SAW Decision Modeling Agent *(Pendamping Anggota 4)*
* **Cakupan File:** `src/saw_ranking.py`
* **Tanggung Jawab:**
  * Menerima matriks keputusan $X$ ($17 \times 4$) serta vektor bobot $W$ dari `correlation_weights.csv`.
  * Menerapkan normalisasi *Benefit* dan *Cost* dengan penanganan aman untuk nilai negatif pada kriteria *Benefit* (pergeseran linier sebelum normalisasi) serta nilai `0` pada kriteria *Cost*.
  * Menghitung skor preferensi akhir $V_i = \sum_{j=1}^{m} W_j \cdot R_{ij}$ dan mengurutkannya dari `Rank = 1` hingga `Rank = 17`.
  * Menyediakan fungsi modular `run_saw(decision_matrix, weights, criteria_types)` yang dapat dipanggil ulang berkali-kali oleh Agen 5 saat simulasi.
* **Output Kontrak:** Menyimpan `saw_ranking_baseline.csv` (termasuk kolom matriks ternormalisasi $R_{ij}$, skor $V_i$, dan `Rank`).

### Simulation, QA & Integration Agent *(Pendamping Anggota 5)*
* **Cakupan File:** `src/simulation.py`, `main.py`, `tests/test_pipeline.py`, `README.md`
* **Tanggung Jawab:**
  * Merangkai seluruh modul dari Agen 1–4 menjadi satu eksekusi terpadu di `main.py`.
  * Menjalankan minimal 3 skenario simulasi *what-if*:
    1. Variasi parameter $\alpha$ (`0.2`, `0.5`, `0.8`) terhadap stabilitas peringkat SAW.
    2. Pergeseran bobot kebijakan bisnis (*Ekspansi Volume* vs. *Efisiensi Margin*).
    3. Intervensi operasional (penurunan diskon 25% pada 3 sub-kategori berperingkat bawah).
  * Menghitung koefisien korelasi peringkat Spearman ($\rho$) dan tabel pergeseran peringkat (*Rank Shift*) antara *baseline* dan setiap skenario.
  * Menghasilkan seluruh grafik berkualitas tinggi (300 DPI) ke `outputs/figures/` dan tabel siap cetak ke `outputs/tables/`.
  * Menulis *unit test* di `tests/test_pipeline.py` untuk memvalidasi kontrak data lintas semua 5 modul.

---

## 3. Kontrak Antarmuka Antar-Modul (*Interface Contracts*)
Wajib menjaga stabilitas nama kolom antarmuka berikut:
* **Kunci Join Wajib:** `Sub-Category` (string persis sesuai CSV mentah, jumlah unik tepat 17).
* **Kolom Kriteria Wajib (4 Kriteria):**
  1. `Forecast_Sales` (`benefit`)
  2. `Profit_Margin` (`benefit`)
  3. `Total_Quantity` (`benefit`)
  4. `Avg_Discount` (`cost`)
* **Kolom Target Korelasi:** `Total_Sales`

---

## 4. Protokol Penanganan *Edge Cases* 
1. **Bulan dengan Penjualan `0` (6 Sub-Kategori):**
   * *Masalah:* Rumus MAPE standar akan menghasilkan `inf` atau `NaN`.
   * *Solusi Wajib:* Gunakan **sMAPE** dengan penjaga pembagi nol:
     $$\text{sMAPE} = \frac{100\%}{n} \sum_{t=1}^{n} \frac{|F_t - A_t|}{(|A_t| + |F_t|)/2 + \epsilon}$$
     dengan $\epsilon = 10^{-9}$, serta laporkan **RMSE** dan **MAE**.
2. **Nilai Negatif pada Kriteria *Benefit* (Contoh: `Profit_Margin` pada *Tables*):**
   * *Masalah:* Normalisasi SAW klasik $X_{ij} / \max(X_j)$ akan menghasilkan skor negatif yang mendistorsi bobot.
   * *Solusi Wajib:* Jika $\min(X_j) < 0$ pada kriteria *Benefit*, lakukan pergeseran linier terlebih dahulu: $X'_{ij} = X_{ij} - \min(X_j) + \epsilon$ (atau gunakan normalisasi *Min-Max* $\frac{X_{ij} - \min(X_j)}{\max(X_j) - \min(X_j)}$) dan dokumentasikan langkah tersebut secara eksplisit pada *log* dan laporan.
3. **Nilai Nol pada Kriteria *Cost* (`Avg_Discount`):**
   * *Masalah:* Rumus $\min(X_j) / X_{ij}$ akan error jika ada sub-kategori dengan rata-rata diskon `0.0`.
   * *Solusi Wajib:* Tambahkan konstanta penyeimbang kecil atau gunakan normalisasi *Min-Max* terbalik $\frac{\max(X_j) - X_{ij}}{\max(X_j) - \min(X_j)}$ jika ditemukan nilai `0`.
4. **Encoding File CSV Superstore:**
   * File Kaggle Superstore sering mengandung karakter non-UTF-8 pada nama pelanggan/kota. Selalu gunakan `encoding="latin1"` atau *fallback* `try/except UnicodeDecodeError`.

---

## 5. Alur Kerja Eksekusi Mandiri Agen
Sebelum menyatakan sebuah tugas selesai, agen wajib menjalankan urutan verifikasi berikut:
1. **Baca Konteks:** Periksa `PLANNING.md` dan `RULLES.md` serta pastikan hanya menyentuh file yang menjadi cakupan peran anggota terkait.
2. **Implementasi Modular:** Tulis fungsi murni (*pure functions*) di `src/` dengan *type hints* dan *docstring* yang menjelaskan rumus matematisnya.
3. **Jalankan Pipeline:** Eksekusi `python main.py` dari direktori akar proyek.
4. **Jalankan Tes Otomatis:** Eksekusi `pytest -v` dan pastikan 100% tes lulus tanpa *warning* fatal.
5. **Verifikasi Output:** Pastikan file CSV di `data/processed/` dan gambar di `outputs/figures/` benar-benar terbuat dan tidak kosong.