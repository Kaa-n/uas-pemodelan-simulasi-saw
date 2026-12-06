# Analisis Hasil Peramalan Permintaan Runtun Waktu (*Exponential Smoothing*)

**Dokumen Teknis:** Analisis Luaran Tahap 1 (`src/forecasting.py`)  
**Sumber Data Rujukan:** `data/processed/forecast_results.csv`, `outputs/tables/01_forecast_results.csv`, dan `outputs/figures/01b_forecast_actual_vs_predicted.png`

---

## 1. Desain Evaluasi *Out-of-Sample* dan Penanganan Bulan Penjualan Nol

Untuk menjamin validitas evaluasi prediktif tanpa kebocoran data (*data leakage*), masing-masing dari 17 deret waktu penjualan bulanan (48 periode: `2014-01` s.d. `2017-12`) dipisah secara kronologis menjadi **36 bulan data latih** (`2014-01` s.d. `2016-12`) dan **12 bulan data uji** (`2017-01` s.d. `2017-12`). Tiga keluarga model *Exponential Smoothing* diuji pada skema *train-test* tersebut:
1. ***Single Exponential Smoothing* (SES):** Diimplementasikan secara rekursif eksplisit dengan pencarian *grid* parameter $\alpha \in \{0{,}1; 0{,}2; \dots; 0{,}9\}$. Untuk deret waktu yang dimulai dengan penjualan nol pada `2014-01` (`Copiers`, `Machines`, dan `Supplies`), nilai awal $F_1$ ditetapkan sebesar rata-rata 3 periode pertama.
2. ***Holt's Linear Trend*:** Model dua parameter untuk mengakomodasi tren aditif.
3. ***Holt-Winters Additive Seasonal*:** Model tiga parameter dengan panjang siklus musiman $m = 12$ bulan (memanfaatkan tiga siklus penuh pada 36 bulan data latih).

Karena 6 sub-kategori memiliki bulan tanpa transaksi ($A_t = 0$), metrik MAPE standar tidak terdefinisi akibat pembagian nol. Oleh karena itu, akurasi *out-of-sample* dievaluasi secara konsisten menggunakan **RMSE**, **MAE**, dan **sMAPE** dengan penjaga pembagi nol $\epsilon = 10^{-9}$. Model dengan RMSE uji terendah dipilih per sub-kategori, kemudian dilatih ulang pada keseluruhan 48 bulan untuk menghasilkan proyeksi penjualan bulan ke-49 (`2018-01`) sebagai kriteria **C1 (`Forecast_Sales`)**.

---

## 2. Komparasi Kuantitatif Kandidat Model dan Akurasi Per Sub-Category

Hasil evaluasi akurasi seluruh 17 sub-kategori beserta perbandingan RMSE ketiga kandidat model disajikan pada **Tabel 1**.

**Tabel 1.** Evaluasi Akurasi *Out-of-Sample* (12 Bulan Uji Tahun 2017) dan Proyeksi Bulan ke-49 (`2018-01`) *(Sumber: `outputs/tables/01_forecast_results.csv`)*

| Sub-Category | Model Terbaik | Best Alpha | RMSE (USD) | MAE (USD) | sMAPE (%) | Proyeksi 2018-01 (USD) | SES RMSE | Holt Linear RMSE | Holt-Winters RMSE |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Accessories` | Holt-Winters Seasonal | 0,0000 | 1.975,37 | 1.552,58 | 30,38 | 3.581,41 | 2.356,39 | 2.178,20 | 1.975,37 |
| `Appliances` | Holt-Winters Seasonal | 0,0000 | 1.793,05 | 1.351,07 | 45,43 | 2.578,41 | 2.022,35 | 1.924,23 | 1.793,05 |
| `Art` | Holt Linear | 0,0000 | 296,30 | 222,46 | 31,60 | 780,37 | 336,92 | 296,30 | 325,43 |
| `Binders` | SES ($\alpha=0{,}2$) | 0,2000 | 4.034,92 | 3.623,09 | 63,64 | 7.035,11 | 4.034,92 | 17.543,64 | 5.517,01 |
| `Bookcases` | SES ($\alpha=0{,}7$) | 0,7000 | 1.496,19 | 1.328,22 | 59,27 | 3.338,28 | 1.496,19 | 1.885,28 | 2.562,99 |
| `Chairs` | Holt-Winters Seasonal | 0,0000 | 3.234,32 | 2.772,64 | 44,44 | 4.176,78 | 4.967,29 | 4.845,23 | 3.234,32 |
| `Copiers` | Holt-Winters Seasonal | 0,0000 | 6.247,58 | 4.537,94 | 107,18 | 4.822,27 | 6.334,84 | 6.350,49 | 6.247,58 |
| `Envelopes` | Holt-Winters Seasonal | 0,1251 | 228,98 | 191,06 | 65,93 | 77,48 | 232,15 | 311,03 | 228,98 |
| `Fasteners` | SES ($\alpha=0{,}1$) | 0,1000 | 53,57 | 48,19 | 67,63 | 85,27 | 53,57 | 57,50 | 77,72 |
| `Furnishings` | Holt-Winters Seasonal | 0,0000 | 1.131,66 | 1.003,45 | 43,72 | 2.079,28 | 1.634,87 | 1.729,71 | 1.131,66 |
| `Labels` | Holt Linear | 0,0000 | 244,91 | 181,89 | 62,25 | 353,21 | 249,59 | 244,91 | 275,72 |
| `Machines` | SES ($\alpha=0{,}2$) | 0,2000 | 3.463,88 | 2.807,05 | 85,06 | 4.425,58 | 3.463,88 | 3.487,53 | 4.831,97 |
| `Paper` | Holt-Winters Seasonal | 0,0000 | 721,57 | 447,01 | 18,12 | 1.481,66 | 1.094,21 | 1.008,83 | 721,57 |
| `Phones` | Holt-Winters Seasonal | 0,0000 | 3.650,92 | 2.944,67 | 41,91 | 5.334,40 | 4.020,51 | 3.896,59 | 3.650,92 |
| `Storage` | Holt-Winters Seasonal | 0,0000 | 2.158,94 | 1.831,74 | 32,30 | 3.687,98 | 2.893,42 | 2.704,67 | 2.158,94 |
| `Supplies` | SES ($\alpha=0{,}7$) | 0,7000 | 1.664,96 | 1.361,72 | 114,46 | 1.992,92 | 1.664,96 | 1.779,85 | 2.084,50 |
| `Tables` | SES ($\alpha=0{,}1$) | 0,1000 | 3.858,86 | 3.252,64 | 63,19 | 5.999,60 | 3.858,86 | 5.263,67 | 5.320,95 |
| **Rata-rata / Total** | **9 HW, 6 SES, 2 Holt** | — | **2.132,70** | **1.732,79** | **57,44** | **Total: 51.830,01** | **2.395,00** | **3.265,16** | **2.478,75** |

### 2.1 Keunggulan Seleksi Model Adaptif Dibandingkan Model Seragam
Bukti empiris pada **Tabel 1** menunjukkan bahwa pendekatan seleksi model terbaik per sub-kategori menghasilkan rata-rata **RMSE = `2.132,70 USD`**, lebih rendah dibandingkan apabila seluruh 17 kategori dipaksakan menggunakan satu keluarga model seragam:
* Lebih baik `10,95%` dibandingkan penggunaan **SES saja** (rata-rata RMSE `2.395,00 USD`).
* Lebih baik `34,68%` dibandingkan **Holt Linear saja** (rata-rata RMSE `3.265,16 USD`), di mana pada `Binders` model tren linier mengalami ekstrapolasi berlebih yang melambungkan RMSE hingga `17.543,64 USD`.
* Lebih baik `13,96%` dibandingkan **Holt-Winters Seasonal saja** (rata-rata RMSE `2.478,75 USD`), karena pada sub-kategori dengan volatilitas tak teratur atau intermiten (`Machines`, `Bookcases`, `Tables`, `Binders`), komponen musiman aditif 12 bulan justru menambah variansi galat.

### 2.2 Interpretasi Pola Dinamika Per Kelompok Model
1. **Dominasi Musiman Tahunan (*Holt-Winters Seasonal* — 9 Sub-Category):** Kategori `Paper` mencatat akurasi relatif terbaik dengan **sMAPE = `18,12%`** (RMSE `721,57 USD`), diikuti `Accessories` (`30,38%`), `Storage` (`32,30%`), `Phones` (`41,91%`), `Furnishings` (`43,72%`), `Chairs` (`44,44%`), dan `Appliances` (`45,43%`). Model berhasil menangkap siklus kenaikan permintaan menjelang akhir tahun (kuartal IV), sebagaimana tampak pada kurva uji `Phones` pada **Gambar 1**. Penurunan RMSE yang tajam terjadi khususnya pada `Chairs` (dari `4.967,29` pada SES menjadi `3.234,32` pada Holt-Winters) dan `Storage` (dari `2.893,42` menjadi `2.158,94`).
2. **Stabilitas Level dengan *SES* (6 Sub-Category):** Untuk kategori berfluktuasi acak atau berfrekuensi jarang, SES terbukti lebih tangguh terhadap *overfitting*. Kategori bervolume kecil namun stabil seperti `Fasteners` ($\alpha=0{,}1$) mencatat RMSE terendah absolut sebesar `53,57 USD` (MAE `48,19 USD`), sedangkan `Tables` ($\alpha=0{,}1$) dan `Binders` ($\alpha=0{,}2$) lebih baik dimodelkan dengan peluruhan level halus tanpa komponen tren linier. Sebaliknya, `Bookcases` dan `Supplies` membutuhkan parameter responsif $\alpha = 0{,}7$ untuk mengikuti pergeseran level terkini.
3. **Tren Pertumbuhan Moderat (*Holt Linear* — 2 Sub-Category):** `Art` (RMSE `296,30 USD`, sMAPE `31,60%`) dan `Labels` (RMSE `244,91 USD`, sMAPE `62,25%`) menunjukkan kecenderungan pertumbuhan bertahap yang cukup stabil tanpa lonjakan musiman ekstrem, sehingga *Holt Linear* mengungguli SES maupun *Holt-Winters*.
4. **Anomali sMAPE Tinggi pada Kategori Intermiten:** Sub-kategori `Supplies` (`114,46%`), `Copiers` (`107,18%`), dan `Machines` (`85,06%`) memiliki nilai sMAPE tinggi bukan akibat kegagalan komputasi, melainkan sifat alami sMAPE ketika nilai aktual pada bulan uji bernilai `0` sementara ramalan bernilai positif (yang secara matematis menghasilkan komponen galat lokal mendekati $200\%$). Kondisi ini menegaskan pentingnya melaporkan RMSE dan MAE secara berdampingan dengan sMAPE.

---

## 3. Interpretasi Proyeksi Penjualan Bulan ke-49 (`2018-01`)

Total proyeksi penjualan untuk periode bulan ke-49 (`2018-01`) di seluruh 17 sub-kategori mencapai **`51.830,01 USD`**. Tiga kontributor proyeksi tertinggi adalah `Binders` (**`7.035,11 USD`**), `Tables` (**`5.999,60 USD`**), dan `Phones` (**`5.334,40 USD`**), diikuti `Copiers` (`4.822,27 USD`) dan `Machines` (`4.425,58 USD`). Sementara itu, `Envelopes` (`77,48 USD`) dan `Fasteners` (`85,27 USD`) memiliki proyeksi paling rendah karena skala harga satuan yang kecil serta penyesuaian komponen musiman bulan Januari pada `Envelopes` pasca-puncak Desember.

Sebagaimana terlihat pada **Gambar 1**, proyeksi bulan ke-49 (`2018-01`) pada kategori bermusiman seperti `Phones` (`5.334,40 USD`) secara realistis turun dibandingkan puncak November–Desember tahun 2017 karena model *Holt-Winters* mengakomodasi efek musiman awal tahun, sedangkan proyeksi SES pada `Binders` (`7.035,11 USD`) dan `Tables` (`5.999,60 USD`) merepresentasikan estimasi level rata-rata tertimbang menjelang tahun 2018. Nilai proyeksi inilah yang diteruskan secara langsung sebagai Kriteria C1 (`Forecast_Sales`) pada tahap pembobotan dan pemeringkatan SAW.

![Evaluasi Peramalan Out-of-Sample dan Proyeksi Bulan ke-49](../outputs/figures/01b_forecast_actual_vs_predicted.png)
*Gambar 1. Perbandingan penjualan latih (2014–2016), aktual uji (2017), ramalan out-of-sample (2017), dan titik proyeksi bulan ke-49 (2018-01) pada empat sub-kategori representatif.*
