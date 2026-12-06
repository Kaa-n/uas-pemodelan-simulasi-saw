# RULLES.md — Aturan Ketat Proyek (Kode, Matematis, Data, Kolaborasi 5 Anggota, & Akademik)


## 1. Aturan Integritas Akademik & Dokumentasi

1. **Dilarang *Self-Plagiarism*:** Seluruh kode, struktur repositori, dan narasi laporan harus dibangun baru khusus untuk mata kuliah Pemodelan dan Simulasi. Tidak boleh menyalin kode atau teks dari proyek mata kuliah lain.

2. **Kejujuran Fakta Data:** Laporan wajib menyatakan bahwa data transaksi mencakup periode **Januari 2014 – Desember 2017 (48 bulan)** sesuai isi kolom `Order Date`, meskipun nama file mentah tertulis `(2015-2018)`.

3. **Kewajiban Sitasi Ilmiah:** Setiap pilihan metode dan evaluasi wajib merujuk pada literatur valid yang telah dikumpulkan (minimal: Irsyadi et al., 2026; Saputro & Wibisono, 2021; Boyko & Salabay, 2026; Doğan, 2025) dengan format sitasi **APA 7th Edition**.

4. **Keterjelasan Presentasi (Standar 5 Penyaji):** Tidak boleh memasukkan rumus atau pustaka kompleks yang tidak dipahami oleh anggota tim. Setiap dari 5 anggota wajib menguasai penuh modul dan sub-bab laporan yang menjadi tanggung jawabnya serta memahami alur besar penghubung antar-modul.

## 2. Aturan Pengelolaan Data (*Data Governance*)

1. **Data Mentah Bersifat *Read-Only*:** File `data/raw/Dataset- Superstore (2015-2018).csv` **dilarang keras** diubah, dihapus kolomnya, atau disimpan ulang secara manual lewat Excel. Semua pembersihan harus dilakukan secara terprogram melalui `src/preprocessing.py`.

2. **Reindexing Wajib 48 Bulan:** Agregasi deret waktu bulanan untuk setiap `Sub-Category` wajib menghasilkan tepat 48 baris bulan berurutan. Dilarang membiarkan bulan kosong hilang (*missing timestamp*).

3. **Tanpa *Data Leakage*:** Saat melakukan evaluasi akurasi *Exponential Smoothing* (RMSE, MAE, sMAPE), parameter model hanya boleh dilatih pada 36 bulan pertama (`2014-01` s.d. `2016-12`) dan diuji pada 12 bulan terakhir (`2017-01` s.d. `2017-12`). Pelatihan penuh 48 bulan hanya dilakukan untuk menghasilkan proyeksi bulan ke-49 (`2018-01`).

## 3. Aturan Matematis & Metodologis

1. **Single Exponential Smoothing (SES):**
   $$F_{t+1} = \alpha A_t + (1 - \alpha) F_t, \quad 0 < \alpha < 1$$
   dengan $F_1 = A_1$ (atau rata-rata 3 periode awal jika $A_1 = 0$, dicatat secara konsisten di konfigurasi).

2. **Metrik Evaluasi Peramalan:**
   * **Larangan Keras:** Dilarang menggunakan rumus MAPE standar ($\frac{1}{n}\sum \left|\frac{A_t - F_t}{A_t}\right|$) karena 6 sub-kategori memiliki nilai $A_t = 0$.
   * **Wajib Digunakan:**
     $$\text{RMSE} = \sqrt{\frac{1}{n} \sum_{t=1}^{n} (A_t - F_t)^2}, \qquad \text{MAE} = \frac{1}{n} \sum_{t=1}^{n} |A_t - F_t|$$
     $$\text{sMAPE} = \frac{100\%}{n} \sum_{t=1}^{n} \frac{|F_t - A_t|}{(|A_t| + |F_t|)/2 + 10^{-9}}$$

3. **Konversi Korelasi ke Bobot SAW:**
   * Gunakan korelasi Pearson ($r_j$) antara setiap kriteria $j$ terhadap variabel target (`Total_Sales`).
   * Normalisasi bobot wajib menggunakan nilai absolut:
     $$W_j = \frac{|r_j|}{\sum_{k=1}^{m} |r_k|}$$
   * **Syarat Validasi:** $\left| \sum_{j=1}^{m} W_j - 1.0 \right| < 10^{-6}$ dan seluruh $W_j > 0$.

4. **Normalisasi & Skor Akhir SAW:**
   * Seluruh elemen matriks ternormalisasi $R_{ij}$ wajib berada pada rentang $[0, 1]$ tanpa nilai `NaN`, `inf`, atau angka negatif.
   * Skor akhir dihitung dengan:
     $$V_i = \sum_{j=1}^{m} W_j \cdot R_{ij}$$
   * Pemeringkatan diurutkan secara menurun (*descending*): nilai $V_i$ terbesar mendapat `Rank = 1`.

5. **Validasi Simulasi:**
   * Setiap skenario simulasi (*What-If*) wajib dibandingkan terhadap peringkat *baseline* menggunakan **Spearman Rank Correlation ($\rho$)** dan tabel perubahan posisi (*Rank Shift*).

## 4. Aturan Rekayasa Perangkat Lunak & Kolaborasi Git (5 Anggota)

1. **Bahasa & Versi:** Python `3.10+` dengan dependensi terkunci di `requirements.txt` (`pandas`, `numpy`, `scipy`, `statsmodels`, `matplotlib`, `seaborn`, `pytest`).

2. **Gaya Kode:** Wajib mengikuti standar **PEP 8**, menggunakan *type hints* pada setiap definisi fungsi, serta *docstring* bergaya Google/NumPy.

3. **Dilarang *Hardcoding Path*:** Semua jalur file wajib menggunakan `pathlib.Path` yang berpusat di `src/config.py` agar kode berjalan identik di Windows, macOS, maupun Linux milik ke-5 anggota tim.

4. **Determinisme:** Semua proses perhitungan harus deterministik (menghasilkan angka yang sama persis setiap kali `python main.py` dijalankan).

5. **Strategi *Branching* untuk 5 Anggota:**
   * **Dilarang *push* langsung ke cabang `main`.** Setiap anggota wajib bekerja pada cabang fitur masing-masing agar tidak terjadi konflik kode:
     * Anggota 1: `feat/preprocessing`
     * Anggota 2: `feat/forecasting`
     * Anggota 3: `feat/correlation-weighting`
     * Anggota 4: `feat/saw-ranking`
     * Anggota 5: `feat/simulation-qa`
   * Penggabungan ke `main` wajib melalui **Pull Request (PR)** yang ditinjau (*review*) minimal oleh **1 anggota lain** (disarankan oleh Anggota 1 atau Anggota 5 selaku integrator) setelah `pytest` dinyatakan lulus.

6. **Konvensi *Commit* Git:** Gunakan format *Conventional Commits* dan pastikan riwayat kontribusi di GitHub menampilkan *commit* dari seluruh 5 akun anggota tim:
   * `feat:` untuk fitur/modul baru (contoh: `feat: implementasi pembobotan korelasi pearson`).
   * `fix:` untuk perbaikan bug (contoh: `fix: tangani nilai negatif profit pada normalisasi saw`).
   * `docs:` untuk pembaruan dokumentasi/laporan.
   * `test:` untuk penambahan *unit test*.

## 5. Aturan Visualisasi & Luaran Laporan

1. **Resolusi Grafik:** Semua grafik disimpan dalam format `.png` beresolusi minimal **300 DPI** di `outputs/figures/`.

2. **Kelengkapan Grafik:** Setiap grafik wajib memiliki judul yang informatif, label sumbu X dan Y lengkap dengan satuan, legenda yang tidak menutupi data, serta palet warna yang ramah cetak (*colorblind-friendly*).

3. **Format Angka Tabel:** Ekspor tabel CSV untuk laporan di `outputs/tables/` dibulatkan secara konsisten (2 angka desimal untuk mata uang/persentase, 4 angka desimal untuk bobot $W_j$ dan skor $V_i$).

## 6. Larangan Keras (*Strict Prohibitions*)

* **DILARANG** mengunggah file sampah (`__pycache__/`, `.DS_Store`, `.ipynb_checkpoints/`, file sementara Excel `~$*.xlsx`) ke GitHub — wajib gunakan `.gitignore`.

* **DILARANG** memalsukan atau mengedit manual angka hasil peramalan, korelasi, maupun peringkat SAW di dalam laporan agar terlihat lebih bagus.

* **DILARANG** menggabungkan seluruh kode ke dalam satu file monolitik tanpa fungsi modular.

* **DILARANG** melakukan *force push* (`git push --force`) ke cabang `main` atau menimpa file milik modul anggota lain tanpa koordinasi lewat Pull Request.

* **DILARANG** membiarkan *exception* atau *warning* pembagian nol (`RuntimeWarning: divide by zero`) muncul tanpa penanganan saat eksekusi `main.py`.