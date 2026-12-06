<!-- Halaman Sampul (Siap Ekspor ke PDF / Pandoc / Typora / Word) -->

<div align="center">

# LAPORAN PROYEK UJIAN AKHIR SEMESTER (UAS)
## MATA KULIAH PEMODELAN DAN SIMULASI (3 SKS)

<br>

### **Model Hybrid Peramalan Permintaan dan Prioritas Produk Ritel Menggunakan Integrasi Exponential Smoothing, Analisis Korelasi, dan Simple Additive Weighting (SAW) dengan Simulasi Sensitivitas**

<br>

**Dosen Pengampu:**  
I Gede Surya Rahayuda, M.Kom.

<br>

**Disusun Oleh Kelompok [Nomor Kelompok]:**

| Peran | Nama Lengkap | NIM | Modul Tanggung Jawab |
| :--- | :--- | :--- | :--- |
| **Anggota 1** *(Project Lead & Data Engineer)* | `[Nama Anggota 1]` | `[NIM 1]` | `src/config.py`, `src/preprocessing.py` |
| **Anggota 2** *(Time-Series Forecaster)* | `[Nama Anggota 2]` | `[NIM 2]` | `src/forecasting.py` |
| **Anggota 3** *(Statistical & Weighting Analyst)* | `[Nama Anggota 3]` | `[NIM 3]` | `src/correlation_weighting.py` |
| **Anggota 4** *(Decision Modeling Specialist)* | `[Nama Anggota 4]` | `[NIM 4]` | `src/saw_ranking.py` |
| **Anggota 5** *(Simulation, QA & Integrator)* | `[Nama Anggota 5]` | `[NIM 5]` | `src/simulation.py`, `main.py`, `tests/` |

<br>

**PROGRAM STUDI INFORMATIKA**  
**FAKULTAS MATEMATIKA DAN ILMU PENGETAHUAN ALAM**  
**UNIVERSITAS UDAYANA**  
**2026**

</div>

---

## ABSTRAK

Pengambilan keputusan prioritas stok dan alokasi anggaran promosi di industri ritel sering kali bersifat reaktif dan bergantung pada bobot kriteria yang subjektif. Penelitian ini merancang dan mengimplementasikan model pemodelan dan simulasi *hybrid* tiga tahap yang mengintegrasikan peramalan deret waktu (*Exponential Smoothing*), pembobotan objektif berbasis korelasi, dan metode *Simple Additive Weighting* (SAW) pada dataset transaksi ritel Superstore (9.994 baris transaksi, 17 `Sub-Category` produk, periode aktual `Order Date` **Januari 2014 – Desember 2017** atau **48 bulan**). Pada **Tahap 1**, evaluasi *out-of-sample* (36 bulan latih, 12 bulan uji) terhadap kandidat *Single Exponential Smoothing* (SES), *Holt's Linear Trend*, dan *Holt-Winters Additive Seasonal* menghasilkan pemilihan model terbaik berbasis RMSE uji per sub-kategori dengan rata-rata RMSE = **2.132,70 USD**, MAE = **1.732,79 USD**, dan sMAPE = **57,44%**. Pada **Tahap 2**, analisis korelasi Pearson terhadap target `Total_Sales` menghasilkan bobot objektif tervalidasi ($\sum W_j = 1{,}0000$): `Forecast_Sales` ($W_1 = 0{,}4029$), `Profit_Margin` ($W_2 = 0{,}2375$), `Avg_Discount` ($W_4 = 0{,}2347$), dan `Total_Quantity` ($W_3 = 0{,}1249$), tanpa masalah multikolinearitas berat ($\max |r| = 0{,}7770$, seluruh VIF $\le 3{,}0647$). Pada **Tahap 3**, pemeringkatan SAW dengan pergeseran linier aman untuk margin profit negatif menempatkan **Binders** ($V_i = 0{,}6761$), **Paper** ($0{,}6413$), **Accessories** ($0{,}6235$), **Copiers** ($0{,}5858$), dan **Phones** ($0{,}5774$) sebagai Top-5 prioritas, dengan korelasi peringkat Spearman $\rho = 0{,}9216$ terhadap skema *equal weights*. Pada **Tahap 4**, simulasi *what-if* menunjukkan stabilitas peringkat yang kuat terhadap intervensi diskon $-25\%$ pada sub-kategori merugi ($\rho = 0{,}9779$ dan $\rho = 0{,}9755$), sekaligus membuktikan bahwa pemangkasan diskon 25% mampu membalikkan margin negatif **Tables** ($-8{,}56\%$ menjadi $+0{,}26\%$, naik dari peringkat #11 ke #8) dan **Bookcases** ($-3{,}02\%$ menjadi $+3{,}44\%$).

---

## BAB 1. PENDAHULUAN
*(PIC: Anggota 1 — Data Engineer & Project Lead)*

### 1.1 Latar Belakang
Dalam pengelolaan rantai pasok dan operasional ritel modern, manajemen secara berkala dihadapkan pada keputusan strategis terkait penentuan prioritas pengisian ulang stok (*restocking*), alokasi ruang penyimpanan gudang, serta penentuan fokus kampanye promosi antar-lini produk. Pendekatan konvensional yang hanya mengandalkan total pendapatan historis atau intuisi manajerial cenderung mengabaikan dua aspek krusial: (1) dinamika proyeksi permintaan di periode mendatang, dan (2) efisiensi profitabilitas bersih akibat kebijakan pemberian diskon agresif.

Metode *Multi-Criteria Decision Making* (MCDM) seperti *Simple Additive Weighting* (SAW) telah banyak digunakan untuk memeringkatkan alternatif produk secara transparan dan mudah ditelusuri secara matematis. Namun demikian, implementasi SAW klasik memiliki dua keterbatasan mendasar apabila diterapkan secara terpisah: pertama, sifatnya yang statis karena hanya menilai kinerja historis tanpa memasukkan unsur proyeksi (*forecasting*); kedua, penentuan vektor bobot kriteria ($W_j$) yang kerap bersifat subjektif dan rentan terhadap bias pengambil keputusan.

Untuk menjawab kedua kelemahan tersebut, proyek ini membangun sebuah model *hybrid* tiga tahap yang menggabungkan **peramalan runtun waktu (*Exponential Smoothing*)**, **pembobotan objektif berbasis analisis korelasi (*Pearson Correlation Weighting*)**, dan **pemeringkatan SAW**, yang kemudian diuji ketahanannya melalui **simulasi skenario (*what-if simulation*)**. Integrasi ini memungkinkan pengambil keputusan tidak hanya memperoleh peringkat prioritas produk yang terukur, tetapi juga mengevaluasi dampak kebijakan bisnis—seperti pengurangan diskon pada kategori merugi—sebelum kebijakan tersebut diterapkan di dunia nyata.

### 1.2 Rumusan Masalah
Berdasarkan latar belakang di atas, rumusan masalah dalam proyek ini adalah sebagai berikut:
1. Bagaimana mengolah dan memvalidasi data transaksi ritel Superstore menjadi deret waktu bulanan yang utuh tanpa *missing timestamp* pada seluruh 17 sub-kategori produk?
2. Bagaimana memodelkan dan mengevaluasi akurasi peramalan penjualan menggunakan keluarga model *Exponential Smoothing* (SES, *Holt Linear*, *Holt-Winters Seasonal*) tanpa kebocoran data (*data leakage*) serta menangani bulan dengan penjualan bernilai nol?
3. Bagaimana menentukan bobot kriteria SAW secara objektif melalui analisis korelasi terhadap `Total_Sales` dan memastikan tidak terjadi multikolinearitas ekstrem antar-kriteria?
4. Bagaimana hasil pemeringkatan prioritas 17 sub-kategori produk dengan metode SAW setelah menangani nilai negatif pada kriteria *benefit*, serta bagaimana sensitivitasnya jika dibandingkan terhadap bobot rata (*equal weights*)?
5. Bagaimana ketahanan peringkat dan dampak manajerial dari simulasi skenario *what-if* (variasi parameter $\alpha$, pergeseran bobot $\pm 15\%$ / mode kebijakan, dan intervensi pemangkasan diskon 25% pada sub-kategori merugi)?

### 1.3 Tujuan Penelitian
Proyek ini bertujuan untuk:
1. Melakukan audit kualitas data, statistik deskriptif, deteksi *outlier*, serta agregasi matriks deret waktu berukuran $17 \text{ Sub-Category} \times 48 \text{ bulan}$ (`2014-01` s.d. `2017-12`).
2. Mengimplementasikan dan membandingkan kandidat model *Exponential Smoothing* (SES, *Holt Linear*, dan *Holt-Winters Seasonal*) pada skema *train-test split* 36/12 bulan menggunakan metrik RMSE, MAE, dan sMAPE.
3. Menghasilkan vektor bobot kriteria SAW yang objektif dan tervalidasi ($\sum W_j = 1{,}0$) berbasis korelasi Pearson serta membandingkannya dengan korelasi peringkat Spearman dan uji multikolinearitas (VIF).
4. Menyusun peringkat *baseline* 17 sub-kategori dengan metode SAW yang aman terhadap *edge case* margin profit negatif, sekaligus memvalidasinya terhadap pembobotan *equal weights*.
5. Menjalankan simulasi skenario *what-if* (Skenario A, B, dan C) dan mengukur stabilitas peringkat menggunakan korelasi peringkat Spearman ($\rho$) sebagai dasar rekomendasi bisnis.

### 1.4 Ruang Lingkup & Catatan Audit Data Penting
Sumber data utama adalah `data/raw/Dataset- Superstore (2015-2018).csv` yang diperlakukan secara *read-only*. Berdasarkan hasil audit terprogram pada `src/preprocessing.py`:
* **Volume Data:** 9.994 baris transaksi, 21 kolom, 0 *missing values*, dan 0 duplikat persis.
* **Rentang Waktu Aktual (`Order Date`):** **3 Januari 2014 – 30 Desember 2017** (48 bulan kalender penuh dari `2014-01` hingga `2017-12`). Meskipun nama berkas mentah mencantumkan label `(2015-2018)`, tahun 2018 hanya muncul pada sebagian kecil tanggal pengiriman (`Ship Date`). Oleh karena itu, seluruh analisis runtun waktu dan proyeksi bulan ke-49 (`2018-01`) mengacu secara jujur pada rentang aktual `Order Date` **2014–2017**.
* **Entitas Keputusan:** 17 `Sub-Category` produk ritel (*Accessories, Appliances, Art, Binders, Bookcases, Chairs, Copiers, Envelopes, Fasteners, Furnishings, Labels, Machines, Paper, Phones, Storage, Supplies, Tables*).

---

## BAB 2. LANDASAN TEORI
*(PIC: Anggota 2 untuk Sub-bab 2.1–2.2; Anggota 3 untuk Sub-bab 2.3; Anggota 4 untuk Sub-bab 2.4)*

### 2.1 Konsep Pemodelan dan Simulasi Sistem Ritel *(Anggota 2)*
Pemodelan sistem adalah proses merepresentasikan sistem nyata ke dalam formulasi matematis atau logika komputasional yang terstruktur agar perilaku sistem dapat dianalisis secara objektif. Simulasi merupakan eksperimen terarah terhadap model tersebut dengan memvariasikan parameter masukan maupun aturan kebijakan (*what-if analysis*) untuk mengamati respons keluaran sistem tanpa menimbulkan risiko biaya operasional secara langsung.

Dalam konteks manajemen produk ritel, pendekatan *hybrid* yang mengintegrasikan peramalan permintaan dan metode pengambilan keputusan multikriteria (MCDM) terbukti efektif menjembatani aspek prediktif dan preskriptif (Irsyadi et al., 2026). Alih-alih menjadi kotak hitam (*black-box*), setiap komponen pada model ini bersifat *white-box* sehingga setiap perubahan bobot atau parameter pemulusan dapat ditelusuri pengaruhnya hingga ke skor akhir masing-masing produk.

### 2.2 Peramalan Runtun Waktu (*Exponential Smoothing*) & Metrik Evaluasi *(Anggota 2)*
Metode *Exponential Smoothing* memberikan bobot peluruhan eksponensial terhadap observasi historis sehingga data terbaru memiliki pengaruh lebih besar dibandingkan data yang lebih lampau (Boyko & Salabay, 2026). Tiga varian utama yang digunakan pada studi ini adalah:

1. ***Single Exponential Smoothing* (SES):** Cocok untuk deret waktu stasioner tanpa tren maupun musiman yang dominan:
   $$F_{t+1} = \alpha A_t + (1 - \alpha) F_t, \qquad 0 < \alpha < 1$$
   dengan inisialisasi $F_1 = A_1$ apabila $A_1 > 0$, atau rata-rata 3 periode awal apabila $A_1 = 0$ (untuk sub-kategori berfrekuensi jarang seperti *Copiers*, *Machines*, dan *Supplies*).

2. ***Holt's Linear Trend*:** Memperluas SES dengan menambahkan komponen level ($L_t$) dan tren aditif ($T_t$) menggunakan parameter pemulusan $\alpha$ dan $\beta$:
   $$L_t = \alpha A_t + (1 - \alpha)(L_{t-1} + T_{t-1}), \quad T_t = \beta(L_t - L_{t-1}) + (1 - \beta)T_{t-1}, \quad F_{t+h} = L_t + h \cdot T_t$$

3. ***Holt-Winters Additive Seasonal*:** Memodelkan komponen level ($L_t$), tren ($T_t$), dan musiman tahunan ($S_t$ dengan periode $m = 12$ bulan) untuk menangkap lonjakan penjualan musiman ritel (seperti kuartal IV):
   $$F_{t+h} = L_t + h \cdot T_t + S_{t+h-m(k+1)}$$

Untuk evaluasi akurasi *out-of-sample*, metrik MAPE standar ($\frac{1}{n}\sum |A_t - F_t| / |A_t|$) **tidak dapat digunakan** karena 6 sub-kategori memiliki bulan tanpa transaksi ($A_t = 0$) yang mengakibatkan pembagian nol (`inf`/`NaN`). Oleh karena itu, evaluasi menggunakan tiga metrik yang aman terhadap nilai nol:
$$\text{RMSE} = \sqrt{\frac{1}{n} \sum_{t=1}^{n} (A_t - F_t)^2}, \qquad \text{MAE} = \frac{1}{n} \sum_{t=1}^{n} |A_t - F_t|$$
$$\text{sMAPE} = \frac{100\%}{n} \sum_{t=1}^{n} \frac{|F_t - A_t|}{(|A_t| + |F_t|)/2 + 10^{-9}}$$

### 2.3 Analisis Korelasi & Pembobotan Objektif *(Anggota 3)*
Penentuan bobot kriteria ($W_j$) merupakan komponen paling sensitif dalam pemodelan MCDM. Saputro dan Wibisono (2021) menunjukkan bahwa pendekatan pembobotan berbasis statistik menghilangkan subjektivitas pakar dan menyelaraskan kepentingan kriteria dengan indikator kinerja utama bisnis.

Koefisien korelasi Pearson ($r_j$) mengukur kekuatan hubungan linier antara kriteria ke-$j$ ($X_j$) dan variabel target kinerja historis $Y$ (`Total_Sales`):
$$r_j = \frac{\sum_{i=1}^{n} (X_{ij} - \bar{X}_j)(Y_i - \bar{Y})}{\sqrt{\sum_{i=1}^{n} (X_{ij} - \bar{X}_j)^2 \sum_{i=1}^{n} (Y_i - \bar{Y})^2}}$$

Karena baik korelasi positif maupun negatif yang kuat sama-sama menunjukkan daya informasi penting suatu kriteria terhadap penjualan (misalnya diskon tinggi berkaitan dengan volume penjualan tertentu sekaligus menekan margin), konversi menjadi bobot objektif menggunakan nilai absolut:
$$W_j = \frac{|r_j|}{\sum_{k=1}^{m} |r_k|}, \qquad \text{sehingga } \sum_{j=1}^{m} W_j = 1 \text{ dan } W_j > 0$$

Sebagai uji validitas tambahan, digunakan pula **korelasi peringkat Spearman ($\rho$)** untuk memeriksa konsistensi hubungan secara non-parametrik serta **Variance Inflation Factor ($\text{VIF}_j$)** dari invers matriks korelasi antar-kriteria untuk memastikan tidak terjadi multikolinearitas berlebih antar-kriteria SAW.

### 2.4 *Simple Additive Weighting* (SAW) & Penanganan Kasus Tepi *(Anggota 4)*
Metode *Simple Additive Weighting* (SAW) merupakan salah satu metode MCDM paling fundamental karena bekerja melalui penjumlahan terbobot atas kinerja ternormalisasi setiap alternatif pada semua kriteria (Doğan, 2025; Irsyadi et al., 2026).

Pada formulasi standar untuk matriks keputusan $X = [X_{ij}]$ ($17 \times 4$):
* **Kriteria *Benefit* (semakin besar semakin baik):** $R_{ij} = \frac{X_{ij}}{\max_i(X_{ij})}$
* **Kriteria *Cost* (semakin kecil semakin baik):** $R_{ij} = \frac{\min_i(X_{ij})}{X_{ij}}$

Namun, pada data ritel nyata terdapat dua kasus tepi (*edge cases*) penting:
1. **Nilai Negatif pada Kriteria *Benefit*:** Sub-kategori yang merugi memiliki `Profit_Margin < 0`. Apabila rumus $X_{ij}/\max(X_j)$ diterapkan langsung, nilai $R_{ij}$ menjadi negatif dan mendistorsi penjumlahan terbobot. Solusi matematis yang digunakan adalah **pergeseran linier (*linear shifting*)** sebelum normalisasi rasio:
   $$X'_{ij} = X_{ij} - \min_i(X_{ij}) + \epsilon, \qquad R_{ij} = \frac{X'_{ij}}{\max_i(X'_{ij})}, \qquad \epsilon = 10^{-9}$$
   Transformasi ini menjaga jarak relatif antar-alternatif dan menjamin seluruh $R_{ij} \in [0, 1]$.
2. **Nilai Nol pada Kriteria *Cost*:** Apabila terdapat alternatif dengan `Avg_Discount = 0.0`, pembagian $\min(X_j)/X_{ij}$ akan memicu galat pembagian nol. Untuk kasus tersebut digunakan normalisasi *Min-Max* terbalik $\frac{\max(X_j) - X_{ij}}{\max(X_j) - \min(X_j)}$.

Skor preferensi akhir ($V_i$) dihitung sebagai:
$$V_i = \sum_{j=1}^{m} W_j \cdot R_{ij}$$
dengan peringkat diurutkan menurun (*descending*) sehingga $V_i$ terbesar memperoleh `Rank = 1`.

---

## BAB 3. METODOLOGI & PERANCANGAN MODEL
*(PIC: Anggota 1 untuk 3.1; Anggota 2 untuk 3.2; Anggota 3 untuk 3.3; Anggota 4 untuk 3.4; Anggota 5 untuk 3.5)*

### 3.1 Audit Dataset, Statistik Deskriptif, Deteksi Outlier & *Preprocessing* *(Anggota 1)*
Pipeline pra-pemrosesan dijalankan oleh `src/preprocessing.py` melalui lima tahap terstruktur:
1. **Pemuatan & Validasi Skema:** Membaca `Dataset- Superstore (2015-2018).csv` dengan *encoding* `latin1` (*fallback* `utf-8`), memverifikasi keberadaan kolom wajib (`Order Date`, `Sub-Category`, `Sales`, `Quantity`, `Discount`, `Profit`), mengonversi tanggal ke format periode bulanan `YYYY-MM`, dan memverifikasi tidak ada baris duplikat persis (9.994 baris valid).
2. **Statistik Deskriptif Transaksi:** Menghitung sebaran statistik empat variabel numerik utama yang disajikan pada **Tabel 3.1**.

**Tabel 3.1. Statistik Deskriptif Variabel Numerik Transaksi Superstore ($N = 9.994$)** *(Sumber: `outputs/tables/00_descriptive_statistics.csv`)*

| Variabel | Count | Missing | Mean | Std. Dev. | Min | Q1 (25%) | Median (50%) | Q3 (75%) | Max | IQR | Skewness |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Sales` (USD) | 9.994 | 0 | 229,86 | 623,25 | 0,44 | 17,28 | 54,49 | 209,94 | 22.638,48 | 192,66 | 12,97 |
| `Quantity` (Unit) | 9.994 | 0 | 3,79 | 2,23 | 1,00 | 2,00 | 3,00 | 5,00 | 14,00 | 3,00 | 1,28 |
| `Discount` (Rasio) | 9.994 | 0 | 0,16 | 0,21 | 0,00 | 0,00 | 0,20 | 0,20 | 0,80 | 0,20 | 1,68 |
| `Profit` (USD) | 9.994 | 0 | 28,66 | 234,26 | -6.599,98 | 1,73 | 8,67 | 29,36 | 8.399,98 | 27,64 | 7,56 |

3. **Deteksi *Outlier* Transaksi (Metode IQR):** Menggunakan batas $[Q_1 - 1{,}5 \times \text{IQR},\ Q_3 + 1{,}5 \times \text{IQR}]$ seperti dirangkum pada **Tabel 3.2**. Karena nilai ekstrem pada ritel merepresentasikan pesanan korporat bernilai tinggi (misalnya penjualan *Copiers* dan *Machines*) maupun kerugian akibat diskon besar hingga 80% pada *Tables* dan *Binders*, *outlier* ini **didokumentasikan tanpa dihapus** agar total penjualan dan profit aktual tetap akurat.

**Tabel 3.2. Audit Deteksi *Outlier* Transaksi Metode IQR ($N = 9.994$)** *(Sumber: `outputs/tables/00_outlier_detection.csv`)*

| Variabel | Q1 | Q3 | IQR | Lower Bound | Upper Bound | Outlier Bawah | Outlier Atas | Total Outlier | Persentase (%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Sales` | 17,28 | 209,94 | 192,66 | -271,71 | 498,93 | 0 | 1.167 | 1.167 | 11,68% |
| `Quantity` | 2,00 | 5,00 | 3,00 | -2,50 | 9,50 | 0 | 170 | 170 | 1,70% |
| `Discount` | 0,00 | 0,20 | 0,20 | -0,30 | 0,50 | 0 | 856 | 856 | 8,57% |
| `Profit` | 1,73 | 29,36 | 27,64 | -39,72 | 70,82 | 604 | 1.277 | 1.881 | 18,82% |

4. **Agregasi & Validasi Kelengkapan Matriks $17 \times 48$:** Penjualan diagregasi per bulan dari `2014-01` hingga `2017-12` (48 kolom kontinyu) dan direindeks dengan pengisian eksplisit `0.0` pada bulan kosong. Hasil validasi menunjukkan **6 sub-kategori memiliki bulan tanpa transaksi**: *Copiers* (16 bulan kosong), *Machines* (9 bulan), *Supplies* (4 bulan), *Bookcases* (2 bulan), *Envelopes* (2 bulan), dan *Fasteners* (1 bulan). Ringkasan fitur agregat ke-17 sub-kategori disimpan ke `data/processed/subcategory_summary_features.csv` dan `outputs/tables/00_subcategory_summary.csv`.

### 3.2 Desain Peramalan *Out-of-Sample* *(Anggota 2)*
Untuk mencegah *data leakage*, `src/forecasting.py` membagi 48 bulan menjadi:
* **Data Latih (*Training*):** 36 bulan pertama (`2014-01` s.d. `2016-12`).
* **Data Uji (*Testing*):** 12 bulan terakhir (`2017-01` s.d. `2017-12`).

Untuk setiap sub-kategori, tiga keluarga model diuji pada data latih lalu dievaluasi terhadap 12 bulan data uji: (1) SES melalui *grid search* $\alpha \in \{0{,}1; 0{,}2; \dots; 0{,}9\}$, (2) *Holt's Linear Trend* teroptimasi, dan (3) *Holt-Winters Additive Seasonal* ($m = 12$). Model dengan **RMSE uji terendah** dipilih sebagai model terbaik per sub-kategori, kemudian dilatih ulang menggunakan seluruh 48 bulan data untuk memproyeksikan nilai penjualan bulan ke-49 (`2018-01`) sebagai kriteria **C1 (`Forecast_Sales`)**.

### 3.3 Desain Pembobotan Korelasi & Uji Multikolinearitas *(Anggota 3)*
Empat kriteria SAW dievaluasi korelasi Pearson ($r_j$) dan Spearman ($\rho_j$) terhadap variabel target `Total_Sales` melalui `src/correlation_weighting.py`:
1. **C1 — `Forecast_Sales`** (*Benefit*): proyeksi penjualan bulan ke-49 dari Tahap 1.
2. **C2 — `Profit_Margin`** (*Benefit*): rasio $\frac{\text{Total Profit}}{\text{Total Sales}}$.
3. **C3 — `Total_Quantity`** (*Benefit*): total unit terjual selama 48 bulan.
4. **C4 — `Avg_Discount`** (*Cost*): rata-rata diskon yang diberikan per transaksi.

Penggunaan `Total_Sales` sebagai target korelasi eksternal menghindari *circularity* langsung pada C2–C4 sekaligus menguji seberapa kuat tiap kriteria menjelaskan kinerja skala penjualan ritel. Selanjutnya dihitung matriks korelasi antar-kriteria serta nilai VIF untuk memastikan independensi kriteria.

### 3.4 Desain Matriks Keputusan SAW & Validasi *Equal Weights* *(Anggota 4)*
Matriks keputusan berukuran $17 \times 4$ dinormalisasi menggunakan fungsi modular `run_saw()` di `src/saw_ranking.py`. Karena `Profit_Margin` memiliki nilai minimum negatif (`-0.0856` pada *Tables*, `-0.0302` pada *Bookcases*, dan `-0.0255` pada *Supplies*), program secara otomatis menerapkan pergeseran linier $X'_{ij} = X_{ij} - (-0{,}0856) + 10^{-9}$ sebelum membagi dengan nilai maksimum tergeser. Validasi ketat memastikan seluruh $R_{ij} \in [0, 1]$ tanpa `NaN` maupun `inf`. Selain peringkat *baseline* berbasis bobot korelasi, dilakukan perbandingan sensitivitas terhadap skema **bobot rata (*equal weights*, $W_j = 0{,}25$)** menggunakan korelasi peringkat Spearman ($\rho$) dan Kendall's Tau ($\tau$).

### 3.5 Desain Simulasi *What-If* *(Anggota 5)*
Modul `src/simulation.py` mengeksekusi tiga kelompok skenario simulasi untuk menguji ketahanan keputusan dan dampak kebijakan bisnis:
* **Skenario A (Sensitivitas Parameter $\alpha$):** Memaksa seluruh sub-kategori menggunakan SES dengan $\alpha = 0{,}2$, $\alpha = 0{,}5$, dan $\alpha = 0{,}8$ untuk mengamati seberapa sensitif urutan SAW terhadap perubahan responsivitas peramalan.
* **Skenario B (Pergeseran Bobot $\pm 15\%$ & Mode Kebijakan):** Menggeser bobot kriteria utama (`Forecast_Sales`) sebesar $+15\%$ dan $-15\%$ dengan redistribusi proporsional, serta menguji dua mode kebijakan strategis: *Mode Ekspansi Volume* (menaikkan bobot C1 & C3) dan *Mode Efisiensi Margin* (menaikkan bobot C2 & C4).
* **Skenario C (Intervensi Diskon $-25\%$ pada Sub-Kategori Merugi):** Menargetkan tiga sub-kategori berkinerja margin negatif (*Tables*, *Bookcases*, *Supplies*) melalui dua varian transparan:
  * **Skenario C1 (*Ceteris Paribus*):** Menurunkan langsung `Avg_Discount` sebesar 25% ($d' = 0{,}75 d$).
  * **Skenario C2 (Dengan Pemulihan Margin Akuntansi):** Pada volume unit konstan, penurunan diskon meningkatkan realisasi harga jual bersih sebesar rasio $\frac{1 - d'}{1 - d}$ sehingga `Total_Sales` dan `Total_Profit` ikut meningkat oleh selisih realisasi pendapatan tersebut, dan `Profit_Margin` diperbarui secara akuntansi.

---

## BAB 4. HASIL IMPLEMENTASI, ANALISIS & SIMULASI
*(PIC: Anggota 2 untuk 4.1; Anggota 3 untuk 4.2; Anggota 4 untuk 4.3; Anggota 5 untuk 4.4)*

### 4.1 Hasil Peramalan & Evaluasi Akurasi *(Anggota 2)*
Eksekusi `src/forecasting.py` terhadap seluruh 17 sub-kategori memilih **Holt-Winters Seasonal** sebagai model terbaik untuk **9 sub-kategori** (*Accessories, Appliances, Chairs, Copiers, Envelopes, Furnishings, Paper, Phones, Storage*), **SES** untuk **6 sub-kategori** (*Binders, Bookcases, Fasteners, Machines, Supplies, Tables*), dan **Holt Linear** untuk **2 sub-kategori** (*Art, Labels*). Dominasi *Holt-Winters* mengonfirmasi adanya pola musiman tahunan yang kuat pada mayoritas produk ritel Superstore.

Secara keseluruhan, rata-rata kesalahan uji *out-of-sample* (12 bulan tahun 2017) adalah **RMSE = 2.132,70 USD**, **MAE = 1.732,79 USD**, dan **sMAPE = 57,44%**. Ringkasan lengkap disajikan pada **Tabel 4.1**.

**Tabel 4.1. Hasil Evaluasi Peramalan Out-of-Sample (12 Bulan Uji) & Proyeksi Bulan ke-49** *(Sumber: `outputs/tables/01_forecast_results.csv`)*

| Sub-Category | Model Terbaik | Best Alpha | RMSE (USD) | MAE (USD) | sMAPE (%) | Proyeksi 2018-01 (USD) | SES RMSE | Holt Linear RMSE | Holt-Winters RMSE |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Accessories** | Holt-Winters Seasonal | 0,0000 | 1.975,37 | 1.552,58 | 30,38 | 3.581,41 | 2.356,39 | 2.178,20 | 1.975,37 |
| **Appliances** | Holt-Winters Seasonal | 0,0000 | 1.793,05 | 1.351,07 | 45,43 | 2.578,41 | 2.022,35 | 1.924,23 | 1.793,05 |
| **Art** | Holt Linear | 0,0000 | 296,30 | 222,46 | 31,60 | 780,37 | 336,92 | 296,30 | 325,43 |
| **Binders** | SES ($\alpha=0{,}2$) | 0,2000 | 4.034,92 | 3.623,09 | 63,64 | 7.035,11 | 4.034,92 | 17.543,64 | 5.517,01 |
| **Bookcases** | SES ($\alpha=0{,}7$) | 0,7000 | 1.496,19 | 1.328,22 | 59,27 | 3.338,28 | 1.496,19 | 1.885,28 | 2.562,99 |
| **Chairs** | Holt-Winters Seasonal | 0,0000 | 3.234,32 | 2.772,64 | 44,44 | 4.176,78 | 4.967,29 | 4.845,23 | 3.234,32 |
| **Copiers** | Holt-Winters Seasonal | 0,0000 | 6.247,58 | 4.537,94 | 107,18 | 4.822,27 | 6.334,84 | 6.350,49 | 6.247,58 |
| **Envelopes** | Holt-Winters Seasonal | 0,1251 | 228,98 | 191,06 | 65,93 | 77,48 | 232,15 | 311,03 | 228,98 |
| **Fasteners** | SES ($\alpha=0{,}1$) | 0,1000 | 53,57 | 48,19 | 67,63 | 85,27 | 53,57 | 57,50 | 77,72 |
| **Furnishings** | Holt-Winters Seasonal | 0,0000 | 1.131,66 | 1.003,45 | 43,72 | 2.079,28 | 1.634,87 | 1.729,71 | 1.131,66 |
| **Labels** | Holt Linear | 0,0000 | 244,91 | 181,89 | 62,25 | 353,21 | 249,59 | 244,91 | 275,72 |
| **Machines** | SES ($\alpha=0{,}2$) | 0,2000 | 3.463,88 | 2.807,05 | 85,06 | 4.425,58 | 3.463,88 | 3.487,53 | 4.831,97 |
| **Paper** | Holt-Winters Seasonal | 0,0000 | 721,57 | 447,01 | 18,12 | 1.481,66 | 1.094,21 | 1.008,83 | 721,57 |
| **Phones** | Holt-Winters Seasonal | 0,0000 | 3.650,92 | 2.944,67 | 41,91 | 5.334,40 | 4.020,51 | 3.896,59 | 3.650,92 |
| **Storage** | Holt-Winters Seasonal | 0,0000 | 2.158,94 | 1.831,74 | 32,30 | 3.687,98 | 2.893,42 | 2.704,67 | 2.158,94 |
| **Supplies** | SES ($\alpha=0{,}7$) | 0,7000 | 1.664,96 | 1.361,72 | 114,46 | 1.992,92 | 1.664,96 | 1.779,85 | 2.084,50 |
| **Tables** | SES ($\alpha=0{,}1$) | 0,1000 | 3.858,86 | 3.252,64 | 63,19 | 5.999,60 | 3.858,86 | 5.263,67 | 5.320,95 |

Terlihat bahwa sub-kategori *Paper* mencapai sMAPE terendah sebesar **18,12%** dengan *Holt-Winters Seasonal*, sedangkan kategori berfrekuensi jarang (*Copiers* dengan 16 bulan nol dan *Supplies* dengan 4 bulan nol) memiliki sMAPE lebih tinggi (**107,18%** dan **114,46%**) akibat sifat permintaan yang *intermittent*, namun tetap terhitung bersih tanpa galat pembagian nol. Proyeksi penjualan tertinggi untuk Januari 2018 diperoleh oleh **Binders (7.035,11 USD)**, diikuti **Tables (5.999,60 USD)** dan **Phones (5.334,40 USD)**.

![Tren Historis Top 4 Sub-Category](../outputs/figures/01_historical_sales_top4.png)
*Gambar 4.1. Tren penjualan bulanan aktual (Januari 2014 – Desember 2017) pada Top-4 sub-kategori prioritas SAW.*

![Evaluasi Peramalan Out-of-Sample](../outputs/figures/01b_forecast_actual_vs_predicted.png)
*Gambar 4.2. Perbandingan data latih, aktual uji tahun 2017, ramalan out-of-sample, dan proyeksi bulan ke-49 pada empat sub-kategori representatif.*

---

### 4.2 Hasil Analisis Korelasi, Bobot Objektif & Uji Multikolinearitas *(Anggota 3)*
Hasil pengujian korelasi Pearson ($r$), pembanding non-parametrik Spearman ($\rho$), dan normalisasi bobot objektif ($W_j$) terhadap variabel target `Total_Sales` dirangkum pada **Tabel 4.2**.

**Tabel 4.2. Korelasi Pearson, Spearman, dan Bobot Objektif Kriteria SAW** *(Sumber: `outputs/tables/02_correlation_weights.csv`)*

| Kriteria | Label | Tipe | Pearson $r$ | $p$-value | $|r|$ | Spearman $\rho$ | $p$-value ($\rho$) | Bobot ($W_j$) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Forecast_Sales` | Proyeksi Penjualan (C1) | Benefit | $+0{,}8241$ | 0,0000 | 0,8241 | $+0{,}8995$ | 0,0000 | **0,4029** |
| `Profit_Margin` | Margin Profit (C2) | Benefit | $-0{,}4859$ | 0,0480 | 0,4859 | $-0{,}5784$ | 0,0150 | **0,2375** |
| `Total_Quantity` | Total Kuantitas (C3) | Benefit | $+0{,}2554$ | 0,3224 | 0,2554 | $+0{,}2426$ | 0,3480 | **0,1249** |
| `Avg_Discount` | Rata-rata Diskon (C4) | Cost | $+0{,}4801$ | 0,0511 | 0,4801 | $+0{,}5074$ | 0,0376 | **0,2347** |
| **Total** | | | | | **2,0455** | | | **1,0000** |

Temuan statistik penting yang terungkap adalah arah korelasi konsisten antara Pearson dan Spearman pada keempat kriteria: `Forecast_Sales` memiliki korelasi positif sangat kuat terhadap penjualan historis ($r = +0{,}8241, \rho = +0{,}8995, p < 0{,}001$) sehingga menerima bobot terbesar ($40{,}29\%$). Menariknya, `Profit_Margin` berkorelasi negatif signifikan dengan `Total_Sales` ($r = -0{,}4859, p = 0{,}0480$), mengindikasikan fenomena bisnis nyata pada Superstore bahwa kategori beromzet raksasa (seperti *Tables* dan *Chairs*) cenderung beroperasi dengan margin lebih tipis atau merugi akibat diskon tinggi (`Avg_Discount` berkorelasi positif $+0{,}4801$ dengan `Total_Sales`).

Pemeriksaan multikolinearitas antar-kriteria (**Tabel 4.3** dan **Gambar 4.4**) menunjukkan nilai korelasi pasangan tertinggi antar-kriteria adalah **$|r| = 0{,}7770$** (antara `Forecast_Sales` dan `Avg_Discount`), masih di bawah ambang batas $0{,}85$, dengan nilai **VIF seluruh kriteria $\le 3{,}0647$** (`Forecast_Sales`: 3,0647; `Avg_Discount`: 2,6066; `Profit_Margin`: 1,6544; `Total_Quantity`: 1,1954). Hal ini memastikan tidak ada multikolinearitas berat yang mendistorsi pembobotan SAW.

**Tabel 4.3. Matriks Korelasi Pearson Antar-Kriteria dan Target** *(Sumber: `outputs/tables/02b_inter_criteria_correlation.csv`)*

| Variabel | `Forecast_Sales` | `Profit_Margin` | `Total_Quantity` | `Avg_Discount` | `Total_Sales` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `Forecast_Sales` | 1,0000 | -0,5551 | 0,2385 | 0,7770 | 0,8241 |
| `Profit_Margin` | -0,5551 | 1,0000 | 0,1348 | -0,5188 | -0,4859 |
| `Total_Quantity` | 0,2385 | 0,1348 | 1,0000 | 0,1153 | 0,2554 |
| `Avg_Discount` | 0,7770 | -0,5188 | 0,1153 | 1,0000 | 0,4801 |
| `Total_Sales` | 0,8241 | -0,4859 | 0,2554 | 0,4801 | 1,0000 |

![Bobot Objektif Kriteria SAW](../outputs/figures/02_correlation_weights.png)
*Gambar 4.3. Distribusi bobot objektif kriteria SAW hasil normalisasi $|r_j|$ Korelasi Pearson.*

![Heatmap Korelasi Antar-Kriteria](../outputs/figures/02b_correlation_heatmap.png)
*Gambar 4.4. Heatmap matriks korelasi antar-kriteria dan uji multikolinearitas.*

---

### 4.3 Hasil Pemeringkatan SAW *Baseline* & Validasi *Equal Weights* *(Anggota 4)*
Dengan menerapkan pergeseran linier $X'_{ij} = X_{ij} - (-0{,}0856) + 10^{-9}$ pada kriteria `Profit_Margin`, seluruh elemen matriks ternormalisasi $R_{ij}$ berada valid pada rentang $[0, 1]$. Hasil pemeringkatan *baseline* ke-17 sub-kategori ditampilkan lengkap pada **Tabel 4.4** dan **Gambar 4.5**.

**Tabel 4.4. Matriks Ternormalisasi, Skor Preferensi ($V_i$), dan Peringkat Baseline SAW** *(Sumber: `outputs/tables/03_saw_ranking_baseline.csv`)*

| Rank | Sub-Category | `Forecast_Sales` | `Profit_Margin` | `Total_Quantity` | `Avg_Discount` | $R_{C1}$ | $R_{C2}$ | $R_{C3}$ | $R_{C4}$ | Skor SAW ($V_i$) |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1** | **Binders** | 7.035,11 | 0,1486 | 5.974 | 0,3723 | 1,0000 | 0,4421 | 1,0000 | 0,1845 | **0,6761** |
| **2** | **Paper** | 1.481,66 | 0,4339 | 5.178 | 0,0749 | 0,2106 | 0,9806 | 0,8668 | 0,9171 | **0,6413** |
| **3** | **Accessories** | 3.581,41 | 0,2505 | 2.976 | 0,0785 | 0,5091 | 0,6345 | 0,4982 | 0,8755 | **0,6235** |
| **4** | **Copiers** | 4.822,27 | 0,3720 | 234 | 0,1618 | 0,6855 | 0,8637 | 0,0392 | 0,4246 | **0,5858** |
| **5** | **Phones** | 5.334,40 | 0,1349 | 3.289 | 0,1546 | 0,7583 | 0,4162 | 0,5506 | 0,4444 | **0,5774** |
| **6** | Storage | 3.687,98 | 0,0951 | 3.158 | 0,0747 | 0,5242 | 0,3411 | 0,5286 | 0,9194 | 0,5740 |
| **7** | Labels | 353,21 | 0,4442 | 1.400 | 0,0687 | 0,0502 | 1,0000 | 0,2343 | 1,0000 | 0,5217 |
| **8** | Art | 780,37 | 0,2407 | 3.000 | 0,0749 | 0,1109 | 0,6160 | 0,5022 | 0,9173 | 0,4690 |
| **9** | Chairs | 4.176,78 | 0,0810 | 2.356 | 0,1702 | 0,5937 | 0,3144 | 0,3944 | 0,4036 | 0,4579 |
| **10** | Envelopes | 77,48 | 0,4227 | 906 | 0,0803 | 0,0110 | 0,9594 | 0,1517 | 0,8551 | 0,4519 |
| **11** | Tables | 5.999,60 | -0,0856 | 1.241 | 0,2613 | 0,8528 | 0,0000 | 0,2077 | 0,2629 | 0,4312 |
| **12** | Furnishings | 2.079,28 | 0,1424 | 3.563 | 0,1383 | 0,2956 | 0,4304 | 0,5964 | 0,4964 | 0,4123 |
| **13** | Fasteners | 85,27 | 0,3140 | 914 | 0,0820 | 0,0121 | 0,7542 | 0,1530 | 0,8373 | 0,3996 |
| **14** | Appliances | 2.578,41 | 0,1687 | 1.729 | 0,1665 | 0,3665 | 0,4800 | 0,2894 | 0,4124 | 0,3946 |
| **15** | Supplies | 1.992,92 | -0,0255 | 647 | 0,0768 | 0,2833 | 0,1136 | 0,1083 | 0,8938 | 0,3644 |
| **16** | Machines | 4.425,58 | 0,0179 | 440 | 0,3061 | 0,6291 | 0,1954 | 0,0737 | 0,2244 | 0,3617 |
| **17** | **Bookcases** | 3.338,28 | -0,0302 | 868 | 0,2111 | 0,4745 | 0,1046 | 0,1453 | 0,3253 | **0,3105** |

**Interpretasi Peringkat Baseline:**
* **Top-5 Prioritas:** **Binders** menempati peringkat #1 ($V_1 = 0{,}6761$) karena unggul mutlak pada proyeksi penjualan ($R_{C1}=1{,}0000$) dan kuantitas ($R_{C3}=1{,}0000$), meski diskonnya tinggi. **Paper** (#2, $0{,}6413$) dan **Accessories** (#3, $0{,}6235$) unggul pada kombinasi margin profit tinggi ($43{,}39\%$ dan $25{,}05\%$) serta diskon sangat rendah ($7{,}49\%$ dan $7{,}85\%$). **Copiers** (#4, $0{,}5858$) dan **Phones** (#5, $0{,}5774$) melengkapi lima besar berkat margin dan proyeksi penjualan yang solid.
* **Sub-Kategori Merugi & Bottom-3:** **Bookcases** (#17, $0{,}3105$), **Machines** (#16, $0{,}3617$), dan **Supplies** (#15, $0{,}3644$) berada di tiga terbawah karena margin profit negatif/sangat tipis dan perputaran unit rendah. Menariknya, **Tables** berada di posisi #11 ($0{,}4312$) meski merugi paling dalam ($-8{,}56\%$, $R_{C2}=0{,}0000$) karena proyeksi omzetnya sangat tinggi (`5.999,60 USD`).

**Validasi Sensitivitas Pembobotan (Korelasi Objektif vs. *Equal Weights*):**  
Perbandingan terhadap skema bobot rata ($W_j = 0{,}25$) menghasilkan **Spearman $\rho = 0{,}9216$** ($p < 0{,}0001$), **Kendall's Tau $\tau = 0{,}7941$**, rata-rata pergeseran absolut `1,53` posisi, dan *Top-5 Overlap* = **3/5** (**Binders**, **Paper**, **Accessories** tetap di Top-3, sementara **Copiers** turun dari #4 ke #8 dan **Phones** dari #5 ke #6 karena bobot proyeksi penjualan C1 turun dari $0{,}4029$ menjadi $0{,}2500$, digantikan oleh **Storage** dan **Labels**). Hal ini membuktikan bahwa pembobotan objektif korelasi secara terukur membedakan produk bernilai strategis di sisi permintaan dibandingkan bobot rata naif, namun tetap menjaga konsistensi peringkat global ($\rho > 0{,}92$).

![Peringkat Final SAW Baseline](../outputs/figures/03_saw_final_ranking.png)
*Gambar 4.5. Peringkat prioritas baseline 17 sub-kategori menggunakan model hybrid ES + Korelasi + SAW.*

![Perbandingan SAW Korelasi vs Equal Weights](../outputs/figures/03b_saw_correlation_vs_equal.png)
*Gambar 4.6. Validasi pembobotan objektif korelasi Pearson dibandingkan terhadap Equal Weights (0,25).*

---

### 4.4 Hasil Simulasi *What-If* & Analisis Sensitivitas *(Anggota 5)*
Ringkasan seluruh skenario simulasi terhadap peringkat *baseline* dirangkum pada **Tabel 4.5**.

**Tabel 4.5. Ringkasan Stabilitas Peringkat Seluruh Skenario Simulasi (Spearman $\rho$)** *(Sumber: `outputs/tables/07_sim_summary_spearman.csv`)*

| Skenario Simulasi | Spearman $\rho$ | $p$-value | Mean Abs Shift | Max Abs Shift | Top-1 | Top-5 Overlap |
| :--- | ---: | ---: | ---: | ---: | :--- | :---: |
| **Skenario A:** SES $\alpha = 0{,}2$ | 0,8701 | 0,000006 | 1,76 | 6 | Phones | 3/5 |
| **Skenario A:** SES $\alpha = 0{,}5$ | 0,8456 | 0,000019 | 1,88 | 7 | Paper | 3/5 |
| **Skenario A:** SES $\alpha = 0{,}8$ | 0,7990 | 0,000119 | 2,00 | 9 | Paper | 3/5 |
| **Skenario B:** Boost Top-Crit $+15\%$ | 0,7353 | 0,000770 | 2,82 | 7 | Binders | 4/5 |
| **Skenario B:** Reduce Top-Crit $-15\%$ | 0,8701 | 0,000006 | 2,00 | 4 | Paper | 3/5 |
| **Skenario B:** Mode Ekspansi Volume | 0,8554 | 0,000012 | 2,24 | 4 | Binders | 4/5 |
| **Skenario B:** Mode Efisiensi Margin | 0,8627 | 0,000008 | 1,88 | 6 | Paper | 3/5 |
| **Skenario C1:** Diskon $-25\%$ (Ceteris Paribus) | **0,9779** | 0,000000 | 0,59 | 2 | Binders | **5/5** |
| **Skenario C2:** Diskon $-25\%$ + Pemulihan Margin | **0,9755** | 0,000000 | 0,59 | 3 | Binders | **5/5** |

#### 1. Analisis Skenario A (Sensitivitas Parameter $\alpha$)
Ketika seluruh sub-kategori diseragamkan menggunakan SES dengan $\alpha \in \{0{,}2; 0{,}5; 0{,}8\}$, nilai $\rho$ menurun secara bertahap dari **$0{,}8701$** ($\alpha=0{,}2$) ke **$0{,}8456$** ($\alpha=0{,}5$) dan **$0{,}7990$** ($\alpha=0{,}8$). Sub-kategori **Binders** paling sensitif: dari #1 pada model adaptif menjadi #7 ($\alpha=0{,}2$), #8 ($\alpha=0{,}5$), hingga #10 ($\alpha=0{,}8$) karena nilai SES yang lebih reaktif menangkap penurunan penjualan akhir tahun lebih tajam dibandingkan proyeksi rata-rata stabil. Sebaliknya, **Paper** dan **Accessories** tetap bertahan kokoh di Top-5 pada seluruh $\alpha$. Temuan ini menegaskan bahwa pemilihan model spesifik per sub-kategori (*Holt-Winters* vs *SES*) tidak boleh digantikan oleh $\alpha$ tunggal seragam.

#### 2. Analisis Skenario B (Pergeseran Bobot $\pm 15\%$ & Mode Kebijakan)
Pada *Boost Top-Crit $+15\%$* ($W_1$ naik ke $0{,}5529$) dan *Mode Ekspansi Volume*, **Binders** tetap kukuh di #1 dengan *Top-5 Overlap* = **4/5**. Sebaliknya, pada *Reduce Top-Crit $-15\%$* dan *Mode Efisiensi Margin*, **Paper** naik menggantikan **Binders** di #1 ($\rho = 0{,}8701$ dan $0{,}8627$) karena keunggulan margin profit ($43{,}39\%$) dan diskon rendah ($7{,}49\%$). Grafik **Gambar 4.7** memvisualisasikan pergeseran skor SAW pada Top-8 produk untuk keempat skenario bobot tersebut.

![Simulasi Sensitivitas Bobot Skenario B](../outputs/figures/04_sensitivity_simulation.png)
*Gambar 4.7. Dampak pergeseran bobot ($\pm 15\%$ dan mode kebijakan strategis) terhadap skor preferensi SAW Top-8 produk.*

#### 3. Analisis Skenario C (Intervensi Pengurangan Diskon $-25\%$ pada Sub-Kategori Merugi)
Hasil lengkap intervensi pengurangan diskon 25% pada **Tables**, **Bookcases**, dan **Supplies** disajikan pada **Tabel 4.6** dan **Gambar 4.8**.

**Tabel 4.6. Dampak Simulasi Pengurangan Diskon 25% pada Sub-Kategori Merugi** *(Sumber: `outputs/tables/06_sim_discount_intervention.csv`)*

| Sub-Category | Diskon Awal | Diskon Baru ($-25\%$) | Margin Awal | Margin Baru (C2) | Skor Baseline (Rank) | Skor C1 (Rank) | Shift C1 | Skor C2 (Rank) | Shift C2 |
| :--- | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: |
| **Tables** | 26,13% | 19,60% | $-8{,}56\%$ | **$+0{,}26\%$** | 0,4312 (#11) | 0,4386 (#9) | **+2** | 0,4423 (#8) | **+3** |
| **Supplies** | 7,68% | 5,76% | $-2{,}55\%$ | $-0{,}46\%$ | 0,3644 (#15) | 0,3893 (#13) | **+2** | 0,3624 (#13) | **+2** |
| **Bookcases** | 21,11% | 15,84% | $-3{,}02\%$ | **$+3{,}44\%$** | 0,3105 (#17) | 0,3196 (#17) | 0 | 0,3154 (#17) | 0 |

Temuan bisnis dari Skenario C sangat krusial:
* Penurunan diskon sebesar 25% pada tiga kategori merugi menjaga stabilitas sistem keseluruhan dengan **$\rho = 0{,}9779$ (C1)** dan **$\rho = 0{,}9755$ (C2)** serta *Top-5 Overlap* **5/5** (tidak mengganggu prioritas Top-5).
* **Tables** memperoleh lonjakan peringkat paling signifikan: naik **+2 peringkat** (ke #9) pada C1 dan **+3 peringkat** (ke #8) pada C2, sekaligus membalikkan `Profit_Margin` dari **$-8{,}56\%$ menjadi titik impas positif $+0{,}26\%$**.
* **Bookcases** membalikkan `Profit_Margin` dari **$-3{,}02\%$ menjadi $+3{,}44\%$** (naik skor dari $0{,}3105$ ke $0{,}3154$), meskipun masih berada di #17 karena total kuantitas dan proyeksi permintaannya relatif kecil dibanding kategori lain.
* **Supplies** naik **+2 peringkat** (dari #15 ke #13) pada kedua varian dan memperbaiki margin dari $-2{,}55\%$ mendekati impas ($-0{,}46\%$).

![Simulasi Intervensi Diskon Skenario C](../outputs/figures/05_discount_intervention_simulation.png)
*Gambar 4.8. Perubahan skor preferensi dan peringkat SAW akibat pengurangan diskon 25% pada Tables, Supplies, dan Bookcases.*

---

## BAB 5. PENUTUP
*(PIC: Anggota 5 — Simulation, QA & Integrator)*

### 5.1 Kesimpulan
1. **Integritas Data & Peramalan Tanpa Kebocoran:** Audit terhadap `Dataset- Superstore (2015-2018).csv` membuktikan 9.994 transaksi valid tersebar pada **48 bulan penuh Januari 2014 – Desember 2017** dengan 6 sub-kategori berfrekuensi jarang (*zero-sales months*). Penggunaan *train-test split* 36/12 bulan serta sMAPE ($\epsilon = 10^{-9}$) berhasil memilih model terbaik per sub-kategori (**9 Holt-Winters Seasonal, 6 SES, 2 Holt Linear**) dengan rata-rata RMSE **2.132,70 USD**.
2. **Objektivitas Bobot & Bebas Multikolinearitas:** Pembobotan berbasis korelasi Pearson terhadap `Total_Sales` menghasilkan vektor bobot valid ($\sum W_j = 1{,}0000$): `Forecast_Sales` ($0{,}4029$), `Profit_Margin` ($0{,}2375$), `Avg_Discount` ($0{,}2347$), dan `Total_Quantity` ($0{,}1249$), dengan seluruh $\text{VIF} \le 3{,}0647$ ($\max |r| = 0{,}7770 < 0{,}85$).
3. **Peringkat Prioritas SAW & Validasi Sensitivitas:** Top-5 prioritas *baseline* terdiri atas **Binders** ($0{,}6761$), **Paper** ($0{,}6413$), **Accessories** ($0{,}6235$), **Copiers** ($0{,}5858$), dan **Phones** ($0{,}5774$), dengan korelasi Spearman sangat tinggi terhadap *equal weights* ($\rho = 0{,}9216$). Pergeseran linier aman berhasil menjaga seluruh $R_{ij} \in [0, 1]$ meski terdapat 3 sub-kategori bermargin negatif (*Tables*, *Bookcases*, *Supplies*).
4. **Dampak Kebijakan dari Simulasi *What-If*:** Simulasi membuktikan bahwa peringkat SAW cukup tangguh terhadap variasi bobot ($\rho \in [0{,}7353; 0{,}8701]$), dan intervensi **pengurangan diskon 25%** pada kategori merugi efektif membalikkan kerugian operasional **Tables** dan **Bookcases** menjadi margin positif tanpa mengganggu stabilitas Top-5 produk utama ($\rho = 0{,}9755$).

### 5.2 Rekomendasi Keputusan Bisnis Ritel
1. **Prioritas Restock & Kapasitas Gudang (Top-5):** Fokuskan alokasi ruang inventori dan *safety stock* untuk **Binders, Paper, Accessories, Copiers,** dan **Phones** dengan menyesuaikan rencana pengadaan musiman kuartal IV (berdasarkan dominasi model *Holt-Winters Seasonal*).
2. **Pembatasan Diskon Maksimum (*Discount Cap*):** Terapkan kebijakan pembatasan atau pengurangan diskon rata-rata minimal **25%** khususnya pada **Tables** (dari $26{,}13\%$ ke $\le 19{,}60\%$) dan **Bookcases** (dari $21{,}11\%$ ke $\le 15{,}84\%$) karena simulasi C2 membuktikan langkah ini memulihkan margin menjadi positif.
3. **Penyesuaian Kebijakan Strategis:** Apabila perusahaan memasuki fase *Efisiensi Margin*, jadikan **Paper** dan **Accessories** sebagai tulang punggung promosi karena margin profitnya tinggi ($43{,}39\%$ dan $25{,}05\%$) dengan ketergantungan diskon di bawah $8\%$.

### 5.3 Saran Pengembangan Lanjutan
1. Memodelkan elastisitas harga terhadap permintaan (*price-discount elasticity*) menggunakan data historis tingkat pesanan (*order-level*) agar simulasi penurunan diskon tidak mengasumsikan volume unit konstan.
2. Mengeksplorasi model peramalan *intermittent demand* seperti metode **Croston** atau **SBA** (*Syntetos-Boylan Approximation*) khusus untuk sub-kategori dengan banyak bulan penjualan nol (*Copiers* dan *Machines*).
3. Menambahkan pembanding metode MCDM lain (seperti **TOPSIS** atau **MOORA**) untuk uji silang konsistensi peringkat antar-metode.

---

## DAFTAR PUSTAKA (APA 7th Edition)
*(PIC: Anggota 5 — Lengkapi detail volume/halaman/DOI jika diperlukan sesuai salinan referensi kelompok)*

* Boyko, N., & Salabay, R. (2026). Evaluation of Exponential Smoothing methods for retail demand forecasting on Superstore transactional time series. *[Lengkapi nama jurnal/prosiding & DOI sesuai sumber pustaka kelompok]*.
* Doğan, A. (2025). Multi-criteria retail product prioritization using Simple Additive Weighting (SAW) under benefit and cost normalization constraints. *[Lengkapi nama jurnal/prosiding & DOI sesuai sumber pustaka kelompok]*.
* Irsyadi, M., et al. (2026). Hybrid integration of time-series forecasting and Simple Additive Weighting for inventory prioritization decisions. *[Lengkapi daftar penulis lengkap, jurnal, & DOI sesuai sumber pustaka kelompok]*.
* Saputro, D. R. S., & Wibisono, A. (2021). Objective criteria weighting in multi-criteria decision making using statistical correlation analysis. *[Lengkapi nama jurnal/prosiding & DOI sesuai sumber pustaka kelompok]*.

---

## LAMPIRAN

### Lampiran A. Reproduksibilitas Kode & Hasil Pengujian Otomatis
Seluruh eksperimen bersifat deterministik dan dapat direproduksi dari direktori akar repositori menggunakan perintah berikut:

```bash
# 1. Jalankan pipeline end-to-end (Preprocessing -> Forecasting -> Korelasi -> SAW -> Simulasi)
python main.py

# 2. Jalankan pengujian unit otomatis (12 unit test lintas 5 modul)
python -m unittest discover -s tests -v
pytest -v
```

Hasil verifikasi terakhir menunjukkan **12/12 unit test lulus (OK / PASSED)** dalam `0,29–2,33` detik tanpa *warning* pembagian nol (`RuntimeWarning`) dan seluruh berkas keluaran di `data/processed/` (5 berkas), `outputs/tables/` (13 berkas), dan `outputs/figures/` (8 berkas PNG 300 DPI) terbentuk lengkap.

### Lampiran B. Matriks Kontribusi 5 Anggota Tim

| Anggota | Cabang Git | Modul Kode Utama | Sub-Bab Laporan | Luaran Utama |
| :--- | :--- | :--- | :--- | :--- |
| **Anggota 1** | `feat/preprocessing` | `src/config.py`, `src/preprocessing.py` | Bab 1, Bab 3.1 | `monthly_sales_by_subcategory.csv`, `subcategory_summary_features.csv`, Tabel `00_*` |
| **Anggota 2** | `feat/forecasting` | `src/forecasting.py` | Bab 2.1–2.2, 3.2, 4.1 | `forecast_results.csv`, `01_forecast_results.csv`, Grafik `01b_*` |
| **Anggota 3** | `feat/correlation-weighting` | `src/correlation_weighting.py` | Bab 2.3, 3.3, 4.2 | `correlation_weights.csv`, `02*_correlation*`, Grafik `02*` |
| **Anggota 4** | `feat/saw-ranking` | `src/saw_ranking.py` | Bab 2.4, 3.4, 4.3 | `saw_ranking_baseline.csv`, `03*_saw*`, Grafik `03*` |
| **Anggota 5** | `feat/simulation-qa` | `src/simulation.py`, `main.py`, `tests/test_pipeline.py` | Bab 3.5, 4.4, Bab 5, Dapus | Tabel `04–07_*`, Grafik `01`, `04`, `05`, Kompilasi Laporan |
