# Analisis Audit Data, Statistik Deskriptif, Deteksi Outlier, dan Pra-Pemrosesan Matriks Runtun Waktu

**Dokumen Teknis:** Analisis Luaran Tahap 0 (`src/preprocessing.py`)  
**Sumber Data Rujukan:** `data/processed/monthly_sales_by_subcategory.csv`, `data/processed/subcategory_summary_features.csv`, `outputs/tables/00_descriptive_statistics.csv`, `outputs/tables/00_outlier_detection.csv`, `outputs/tables/00_subcategory_summary.csv`, dan `outputs/figures/01_historical_sales_top4.png`

---

## 1. Pendahuluan dan Ruang Lingkup Verifikasi Data

Tahap pra-pemrosesan data merupakan fondasi penentu validitas model peramalan dan pengambilan keputusan multikriteria pada penelitian ini. Berkas mentah `data/raw/Dataset- Superstore (2015-2018).csv` diakses dalam mode baca-saja (*read-only*) menggunakan penyandian `latin1` untuk menghindari galat karakter non-UTF-8 pada atribut nama pelanggan dan lokasi geografis. Validasi skema secara terprogram memastikan keenam kolom wajib (`Order Date`, `Sub-Category`, `Sales`, `Quantity`, `Discount`, dan `Profit`) tersedia secara utuh tanpa nilai hilang (*missing values*) maupun baris duplikat persis.

Hasil audit menunjukkan bahwa dataset memuat **9.994 baris transaksi** yang tersebar pada **17 sub-kategori produk ritel**. Satu temuan audit yang krusial bagi integritas ilmiah adalah cakupan waktu aktual kolom `Order Date`, yakni **3 Januari 2014 hingga 30 Desember 2017** (48 bulan kalender penuh dari `2014-01` sampai dengan `2017-12`). Meskipun penamaan berkas mentah mencantumkan label `(2015-2018)`, tahun 2018 hanya muncul pada sebagian tanggal pengiriman (`Ship Date`), sehingga seluruh agregasi deret waktu dan pemodelan selanjutnya secara konsisten mengacu pada rentang aktual transaksi tahun 2014–2017.

---

## 2. Analisis Statistik Deskriptif Transaksi

Evaluasi statistik deskriptif terhadap empat variabel numerik utama pada $N = 9.994$ transaksi disajikan pada **Tabel 1**.

**Tabel 1.** Statistik Deskriptif Variabel Numerik Utama ($N = 9.994$) *(Sumber: `outputs/tables/00_descriptive_statistics.csv`)*

| Variabel | Count | Missing | Mean | Std. Dev. | Min | Q1 (25%) | Median (50%) | Q3 (75%) | Max | IQR | Skewness |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Sales` (USD) | 9.994 | 0 | 229,86 | 623,25 | 0,44 | 17,28 | 54,49 | 209,94 | 22.638,48 | 192,66 | 12,97 |
| `Quantity` (Unit) | 9.994 | 0 | 3,79 | 2,23 | 1,00 | 2,00 | 3,00 | 5,00 | 14,00 | 3,00 | 1,28 |
| `Discount` (Rasio) | 9.994 | 0 | 0,16 | 0,21 | 0,00 | 0,00 | 0,20 | 0,20 | 0,80 | 0,20 | 1,68 |
| `Profit` (USD) | 9.994 | 0 | 28,66 | 234,26 | -6.599,98 | 1,73 | 8,67 | 29,36 | 8.399,98 | 27,64 | 7,56 |

Berdasarkan **Tabel 1**, dapat ditarik empat interpretasi statistik utama:
1. **Ketimpangan Distribusi Penjualan (`Sales`):** Nilai rata-rata penjualan per transaksi (`229,86 USD`) jauh melampaui nilai mediannya (`54,49 USD`) dengan koefisien kemencengan sangat tinggi (*skewness* = `12,97`) dan simpangan baku `623,25 USD`. Hal ini menandakan struktur ritel yang didominasi transaksi ritel bernilai kecil hingga menengah (75% transaksi bernilai $\le 209{,}94$ USD), namun disertai segelintir transaksi korporat bernilai besar hingga `22.638,48 USD`.
2. **Dispersi Ekstrem pada Profitabilitas (`Profit`):** Meskipun rata-rata profit per transaksi positif sebesar `28,66 USD` (median `8,67 USD`), rentang profit sangat lebar mulai dari kerugian sebesar `-6.599,98 USD` hingga keuntungan `8.399,98 USD` (*skewness* = `7,56`). Fenomena ini mengindikasikan adanya transaksi yang mengalami erosi margin parah akibat kebijakan diskon atau struktur harga jual.
3. **Konsentrasi Kebijakan Diskon (`Discount`):** Rata-rata diskon transaksi adalah `0,16` (`16%`) dengan median dan kuartil atas identik pada `0,20` (`20%`), sementara kuartil bawah bernilai `0,00`. Diskon maksimum mencapai `0,80` (`80%`), yang secara langsung berpotensi menekan margin bersih menjadi negatif pada kategori berbiaya pokok tinggi.
4. **Stabilitas Volume Unit per Pesanan (`Quantity`):** Jumlah unit per transaksi memiliki penyebaran paling terkendali (rata-rata `3,79` unit, median `3,00` unit, rentang `1,00`–`14,00` unit, *skewness* = `1,28`).

---

## 3. Interpretasi Deteksi *Outlier* Transaksi (Metode IQR)

Deteksi pencilan dilakukan menggunakan aturan pagar Tukey berbasis *Interquartile Range* ($\text{IQR} = Q_3 - Q_1$) dengan batas bawah $Q_1 - 1{,}5 \times \text{IQR}$ dan batas atas $Q_3 + 1{,}5 \times \text{IQR}$. Ringkasan hasil audit disajikan pada **Tabel 2**.

**Tabel 2.** Hasil Deteksi *Outlier* Transaksi Metode IQR ($N = 9.994$) *(Sumber: `outputs/tables/00_outlier_detection.csv`)*

| Variabel | Q1 | Q3 | IQR | Lower Bound | Upper Bound | Outlier Bawah | Outlier Atas | Total Outlier | Persentase (%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Sales` | 17,28 | 209,94 | 192,66 | -271,71 | 498,93 | 0 | 1.167 | 1.167 | 11,68% |
| `Quantity` | 2,00 | 5,00 | 3,00 | -2,50 | 9,50 | 0 | 170 | 170 | 1,70% |
| `Discount` | 0,00 | 0,20 | 0,20 | -0,30 | 0,50 | 0 | 856 | 856 | 8,57% |
| `Profit` | 1,73 | 29,36 | 27,64 | -39,72 | 70,82 | 604 | 1.277 | 1.881 | 18,82% |

Secara metodologis, proporsi pencilan pada `Profit` (`1.881` transaksi atau `18,82%`, terdiri atas `604` pencilan bawah di bawah `-39,72 USD` dan `1.277` pencilan atas di atas `70,82 USD`) serta `Sales` (`1.167` transaksi atau `11,68%` di atas `498,93 USD`) **tidak dihapus maupun dipangkas (*winsorized*)** dalam pipeline agregasi. Keputusan ini didasarkan pada pertimbangan pemodelan sistem nyata:
* Pencilan atas pada `Sales` dan `Profit` merepresentasikan transaksi peralatan kantor bernilai tinggi (seperti `Copiers` dan `Machines`) yang menjadi kontributor utama pendapatan perusahaan.
* Pencilan bawah pada `Profit` bersama pencilan atas pada `Discount` (`856` transaksi atau `8,57%` di atas `50%`) merepresentasikan fenomena promosi diskon agresif yang menyebabkan kerugian riil. Menghapus transaksi tersebut akan menghasilkan bias optimistis (*survivorship bias*) dan mengaburkan masalah kerugian pada kategori `Tables`, `Bookcases`, dan `Supplies`.

---

## 4. Validasi Kelengkapan Matriks $17 \times 48$ dan Profil 17 Sub-Category

Agregasi total `Sales` per bulan menghasilkan matriks deret waktu berukuran tepat **$17 \text{ baris} \times 48 \text{ kolom}$** (`816` sel periode bulanan dari `2014-01` hingga `2017-12`). Di antara `816` sel tersebut, nilai minimum sel adalah `0,00 USD`, nilai maksimum mencapai `25.314,66 USD`, dan rata-rata penjualan bulanan per sub-kategori sebesar `2.815,20 USD`.

Proses *reindexing* kalender penuh mengidentifikasi tepat **34 sel bernilai `0,00`** (`4,17%` dari total sel matriks) yang terkonsentrasi pada **6 sub-kategori berfrekuensi jarang (*intermittent demand*)**, sedangkan 11 sub-kategori lainnya memiliki transaksi kontinu di seluruh 48 bulan. Profil lengkap ke-17 sub-kategori disajikan pada **Tabel 3**.

**Tabel 3.** Ringkasan Fitur Agregat dan Kelengkapan Runtun Waktu 17 Sub-Category *(Sumber: `outputs/tables/00_subcategory_summary.csv`)*

| Sub-Category | Total Sales (USD) | Mean Sales (USD) | Total Profit (USD) | Mean Profit (USD) | Total Quantity | Avg. Discount (%) | Transaction Count | Profit Margin (%) | Bulan Penjualan 0 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Accessories` | 167.380,32 | 215,97 | 41.936,64 | 54,11 | 2.976 | 7,85 | 775 | 25,05 | 0 |
| `Appliances` | 107.532,16 | 230,76 | 18.138,01 | 38,92 | 1.729 | 16,65 | 466 | 16,87 | 0 |
| `Art` | 27.118,79 | 34,07 | 6.527,79 | 8,20 | 3.000 | 7,49 | 796 | 24,07 | 0 |
| `Binders` | 203.412,73 | 133,56 | 30.221,76 | 19,84 | 5.974 | 37,23 | 1.523 | 14,86 | 0 |
| `Bookcases` | 114.880,00 | 503,86 | -3.472,56 | -15,23 | 868 | 21,11 | 228 | -3,02 | 2 |
| `Chairs` | 328.449,10 | 532,33 | 26.590,17 | 43,10 | 2.356 | 17,02 | 617 | 8,10 | 0 |
| `Copiers` | 149.528,03 | 2.198,94 | 55.617,82 | 817,91 | 234 | 16,18 | 68 | 37,20 | 16 |
| `Envelopes` | 16.476,40 | 64,87 | 6.964,18 | 27,42 | 906 | 8,03 | 254 | 42,27 | 2 |
| `Fasteners` | 3.024,28 | 13,94 | 949,52 | 4,38 | 914 | 8,20 | 217 | 31,40 | 1 |
| `Furnishings` | 91.705,16 | 95,83 | 13.059,14 | 13,65 | 3.563 | 13,83 | 957 | 14,24 | 0 |
| `Labels` | 12.486,31 | 34,30 | 5.546,25 | 15,24 | 1.400 | 6,87 | 364 | 44,42 | 0 |
| `Machines` | 189.238,63 | 1.645,55 | 3.384,76 | 29,43 | 440 | 30,61 | 115 | 1,79 | 9 |
| `Paper` | 78.479,21 | 57,28 | 34.053,57 | 24,86 | 5.178 | 7,49 | 1.370 | 43,39 | 0 |
| `Phones` | 330.007,05 | 371,21 | 44.515,73 | 50,07 | 3.289 | 15,46 | 889 | 13,49 | 0 |
| `Storage` | 223.843,61 | 264,59 | 21.278,83 | 25,15 | 3.158 | 7,47 | 846 | 9,51 | 0 |
| `Supplies` | 46.673,54 | 245,65 | -1.189,10 | -6,26 | 647 | 7,68 | 190 | -2,55 | 4 |
| `Tables` | 206.965,53 | 648,79 | -17.725,48 | -55,57 | 1.241 | 26,13 | 319 | -8,56 | 0 |
| **Total Agregat** | **2.297.200,85** | — | **286.397,03** | — | **37.873** | — | **9.994** | — | **34** |

Analisis terhadap **Tabel 3** mengungkap empat pola struktural yang sangat menentukan perilaku tahap pemodelan berikutnya:
1. **Divergensi Omzet versus Profitabilitas:** `Phones` (`330.007,05 USD`) dan `Chairs` (`328.449,10 USD`) merupakan penyumbang penjualan terbesar, namun profit tertinggi justru dihasilkan oleh `Copiers` (`55.617,82 USD` hanya dari `68` transaksi dengan rata-rata profit `817,91 USD`/transaksi).
2. **Identifikasi Tiga Sub-Kategori Merugi:** Terdapat tiga sub-kategori dengan akumulasi profit dan margin negatif, yaitu `Tables` (`-17.725,48 USD`; margin `-8,56%`; rata-rata diskon `26,13%`), `Bookcases` (`-3.472,56 USD`; margin `-3,02%`; rata-rata diskon `21,11%`), dan `Supplies` (`-1.189,10 USD`; margin `-2,55%`; rata-rata diskon `7,68%`). Kondisi ini menjadi dasar matematis diterapkannya pergeseran linier pada tahap SAW sekaligus target intervensi Skenario C pada tahap simulasi.
3. **Efisiensi Margin Kategori Perlengkapan Kantor:** `Labels` (`44,42%`), `Paper` (`43,39%`), dan `Envelopes` (`42,27%`) mencatat margin profit tertinggi dengan tingkat ketergantungan diskon yang sangat rendah (`6,87%`–`8,03%`).
4. **Pola Runtun Waktu Intermiten dan Musiman:** Sebagaimana terlihat pada **Gambar 1**, kategori berfrekuensi rendah seperti `Copiers` memiliki `16` bulan bernilai `0` (termasuk tiga bulan awal `2014-01` s.d. `2014-03` bernilai `0,0`), diikuti lonjakan transaksi besar secara periodik. Sebaliknya, kategori kontinu seperti `Binders`, `Paper`, dan `Accessories` menunjukkan pola fluktuasi musiman yang jelas menjelang akhir tahun (kuartal IV).

![Tren Penjualan Bulanan Top 4 Sub-Category](../outputs/figures/01_historical_sales_top4.png)
*Gambar 1. Dinamika penjualan bulanan aktual selama 48 periode (2014-01 s.d. 2017-12) pada empat sub-kategori berperingkat teratas SAW.*
