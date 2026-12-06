# Analisis Pembobotan Objektif Berbasis Korelasi, Diagnostik Multikolinearitas, dan Pemeringkatan *Simple Additive Weighting* (SAW)

**Dokumen Teknis:** Analisis Luaran Tahap 2 (`src/correlation_weighting.py`) & Tahap 3 (`src/saw_ranking.py`)  
**Sumber Data Rujukan:** `data/processed/correlation_weights.csv`, `data/processed/saw_ranking_baseline.csv`, `outputs/tables/02_correlation_weights.csv`, `02b_inter_criteria_correlation.csv`, `02c_multicollinearity_vif.csv`, `03_saw_ranking_baseline.csv`, `03b_saw_correlation_vs_equal_weights.csv`, serta grafik `02_correlation_weights.png`, `02b_correlation_heatmap.png`, `03_saw_final_ranking.png`, dan `03b_saw_correlation_vs_equal.png`

---

## 1. Analisis Korelasi Pearson, Pembanding Spearman, dan Pembobotan Objektif

Untuk menghilangkan bias subjektif dalam penentuan bobot kriteria ($W_j$), keempat kriteria keputusan diuji kekuatan hubungannya terhadap variabel target `Total_Sales` ($n = 17$ sub-kategori). Hasil uji parametrik Pearson ($r$) dan pembanding non-parametrik Spearman ($\rho$) beserta hasil normalisasi bobot objektif disajikan pada **Tabel 1**.

**Tabel 1.** Korelasi Pearson, Korelasi Peringkat Spearman, dan Bobot Objektif Kriteria SAW *(Sumber: `outputs/tables/02_correlation_weights.csv`)*

| Kriteria | Label | Tipe | Pearson $r$ | $p$-value ($r$) | $|r|$ | Spearman $\rho$ | $p$-value ($\rho$) | Bobot ($W_j$) | Persentase |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Forecast_Sales` | Proyeksi Penjualan (C1) | Benefit | $+0{,}8241$ | 0,0000 | 0,8241 | $+0{,}8995$ | 0,0000 | **0,4029** | 40,29% |
| `Profit_Margin` | Margin Profit (C2) | Benefit | $-0{,}4859$ | 0,0480 | 0,4859 | $-0{,}5784$ | 0,0150 | **0,2375** | 23,75% |
| `Total_Quantity` | Total Kuantitas (C3) | Benefit | $+0{,}2554$ | 0,3224 | 0,2554 | $+0{,}2426$ | 0,3480 | **0,1249** | 12,49% |
| `Avg_Discount` | Rata-rata Diskon (C4) | Cost | $+0{,}4801$ | 0,0511 | 0,4801 | $+0{,}5074$ | 0,0376 | **0,2347** | 23,47% |
| **Total** | | | | | **2,0455** | | | **1,0000** | **100,00%** |

### 1.1 Interpretasi Statistik dan Fenomena Bisnis Ritel
1. **Konsistensi Arah Pearson vs. Spearman:** Seluruh empat kriteria menunjukkan tanda arah hubungan yang identik dan magnitudo yang sejalan antara uji linier Pearson ($r$) dan uji monotonik Spearman ($\rho$), menandakan hubungan antar-variabel tidak digerakkan secara semu oleh satu pencilan ekstrem saja.
2. **Dominasi Daya Jelaskan `Forecast_Sales` (C1):** Proyeksi penjualan memiliki korelasi positif sangat kuat dan signifikan secara statistik terhadap pendapatan historis ($r = +0{,}8241$, $p < 0{,}0001$; $\rho = +0{,}8995$, $p < 0{,}0001$), sehingga secara objektif memperoleh bobot tertinggi sebesar **`0,4029` (`40,29%`)**.
3. **Paradoks Korelasi Negatif `Profit_Margin` (C2):** Margin profit berkorelasi negatif signifikan dengan `Total_Sales` ($r = -0{,}4859, p = 0{,}0480$; $\rho = -0{,}5784, p = 0{,}0150$). Secara bisnis, temuan ini mengungkap struktur pasar Superstore di mana kategori berpendapatan tinggi seperti `Tables` (`206.965,53 USD`, margin `-8,56%`), `Chairs` (`328.449,10 USD`, margin `8,10%`), dan `Machines` (`189.238,63 USD`, margin `1,79%`) mengorbankan margin demi volume omzet, sementara kategori bermargin tertinggi seperti `Labels` (`44,42%`) dan `Envelopes` (`42,27%`) memiliki omzet relatif kecil. Penggunaan nilai absolut $|r_j|$ memastikan daya informasi krusial dari `Profit_Margin` tetap terwakili dengan bobot **`0,2375` (`23,75%`)**.
4. **Keterkaitan Diskon dan Skala Penjualan (`Avg_Discount`, C4):** Rata-rata diskon berkorelasi positif moderat ($r = +0{,}4801, p = 0{,}0511$; $\rho = +0{,}5074, p = 0{,}0376$), memperoleh bobot **`0,2347` (`23,47%`)**. Kategori beromzet besar cenderung memperoleh pemberian diskon agresif, sehingga dalam kerangka SAW `Avg_Discount` ditempatkan sebagai atribut *Cost* guna menghukum ketergantungan pada diskon tinggi.
5. **Validasi Penjumlahan Bobot:** Jumlah absolut korelasi sebesar `2,0455` dinormalisasi dan diverifikasi menghasilkan $\sum_{j=1}^{4} W_j = \mathbf{1{,}0000}$ tepat (memenuhi syarat $\left|\sum W_j - 1{,}0\right| < 10^{-6}$) dengan seluruh $W_j > 0$, sebagaimana divisualisasikan pada **Gambar 1**.

![Bobot Objektif Kriteria SAW](../outputs/figures/02_correlation_weights.png)
*Gambar 1. Distribusi bobot objektif kriteria SAW hasil normalisasi nilai absolut korelasi Pearson terhadap `Total_Sales`.*

---

## 2. Uji Matriks Korelasi Antar-Kriteria dan Diagnostik Multikolinearitas (VIF)

Untuk memastikan tidak terdapat redundansi ekstrem (*multicollinearity*) yang dapat menyebabkan penghitungan ganda (*double counting*) bobot kriteria pada SAW, dihitung matriks korelasi antar-kriteria (**Tabel 2** & **Gambar 2**) beserta nilai *Variance Inflation Factor* (**Tabel 3**).

**Tabel 2.** Matriks Korelasi Pearson Antar-Kriteria dan Target *(Sumber: `outputs/tables/02b_inter_criteria_correlation.csv`)*

| Variabel | `Forecast_Sales` | `Profit_Margin` | `Total_Quantity` | `Avg_Discount` | `Total_Sales` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `Forecast_Sales` | 1,0000 | -0,5551 | 0,2385 | 0,7770 | 0,8241 |
| `Profit_Margin` | -0,5551 | 1,0000 | 0,1348 | -0,5188 | -0,4859 |
| `Total_Quantity` | 0,2385 | 0,1348 | 1,0000 | 0,1153 | 0,2554 |
| `Avg_Discount` | 0,7770 | -0,5188 | 0,1153 | 1,0000 | 0,4801 |
| `Total_Sales` | 0,8241 | -0,4859 | 0,2554 | 0,4801 | 1,0000 |

**Tabel 3.** Diagnostik *Variance Inflation Factor* (VIF) Empat Kriteria SAW *(Sumber: `outputs/tables/02c_multicollinearity_vif.csv`)*

| Kriteria | `Forecast_Sales` | `Profit_Margin` | `Total_Quantity` | `Avg_Discount` |
| :--- | ---: | ---: | ---: | ---: |
| **VIF** | 3,0647 | 1,6544 | 1,1954 | 2,6066 |

Hasil diagnostik mengonfirmasi bahwa:
* Pasangan antar-kriteria dengan korelasi absolut tertinggi adalah `Forecast_Sales` dan `Avg_Discount` sebesar **`0,7770`**, masih berada di bawah ambang batas multikolinearitas tinggi (`0,85`).
* Hubungan negatif antara `Profit_Margin` dan `Avg_Discount` (`r = -0,5188`) serta `Forecast_Sales` (`r = -0,5551`) mengonfirmasi bahwa diskon yang semakin besar secara sistematis menggerus margin keuntungan.
* Seluruh nilai **VIF berada pada rentang `1,1954` hingga `3,0647`** (jauh di bawah ambang batas kritis VIF $= 5$ maupun $10$). Dengan demikian, keempat kriteria memberikan kontribusi informasi yang saling melengkapi dan layak digunakan secara simultan dalam matriks keputusan SAW.

![Heatmap Korelasi Antar-Kriteria](../outputs/figures/02b_correlation_heatmap.png)
*Gambar 2. Heatmap korelasi Pearson antar-kriteria SAW dan variabel target `Total_Sales`.*

---

## 3. Hasil Pemeringkatan *Baseline* SAW dan Penanganan Kasus Tepi (*Edge Cases*)

### 3.1 Mekanisme Normalisasi Aman Nilai Negatif
Pada matriks keputusan $17 \times 4$, kriteria *Benefit* `Profit_Margin` mengandung nilai minimum negatif sebesar **`-0,0856`** (`Tables`). Untuk mencegah munculnya elemen ternormalisasi $R_{ij} < 0$, modul `src/saw_ranking.py` menerapkan pergeseran linier:
$$X'_{i,\text{Profit\_Margin}} = X_{i,\text{Profit\_Margin}} - (-0{,}0856446) + 10^{-9}$$
sehingga nilai tergeser minimum menjadi $10^{-9}$ (`Tables`, menghasilkan $R_{C2} = 0{,}0000$) dan nilai maksimum menjadi `0,5298` (`Labels`, menghasilkan $R_{C2} = 1{,}0000$). Sementara itu, kriteria *Cost* `Avg_Discount` memiliki minimum positif `0,0687` (`Labels`), sehingga normalisasi $\min(X_j)/X_{ij}$ menghasilkan nilai `1,0000` untuk `Labels` dan `0,1845` untuk `Binders` (`0,3723`).

### 3.2 Peringkat Baseline 17 Sub-Category
Hasil perhitungan lengkap matriks ternormalisasi $R_{ij}$, skor preferensi $V_i = \sum W_j R_{ij}$, dan peringkat akhir disajikan pada **Tabel 4** serta **Gambar 3**.

**Tabel 4.** Matriks Keputusan, Matriks Ternormalisasi ($R_{ij}$), Skor SAW ($V_i$), dan Peringkat Baseline *(Sumber: `outputs/tables/03_saw_ranking_baseline.csv`)*

| Rank | Sub-Category | `Forecast_Sales` | `Profit_Margin` | `Total_Quantity` | `Avg_Discount` | $R_{C1}$ | $R_{C2}$ | $R_{C3}$ | $R_{C4}$ | Skor SAW ($V_i$) |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1** | **Binders** | 7.035,11 | 0,1486 | 5.974 | 0,3723 | 1,0000 | 0,4421 | 1,0000 | 0,1845 | **0,6761** |
| **2** | **Paper** | 1.481,66 | 0,4339 | 5.178 | 0,0749 | 0,2106 | 0,9806 | 0,8668 | 0,9171 | **0,6413** |
| **3** | **Accessories** | 3.581,41 | 0,2505 | 2.976 | 0,0785 | 0,5091 | 0,6345 | 0,4982 | 0,8755 | **0,6235** |
| **4** | **Copiers** | 4.822,27 | 0,3720 | 234 | 0,1618 | 0,6855 | 0,8637 | 0,0392 | 0,4246 | **0,5858** |
| **5** | **Phones** | 5.334,40 | 0,1349 | 3.289 | 0,1546 | 0,7583 | 0,4162 | 0,5506 | 0,4444 | **0,5774** |
| **6** | `Storage` | 3.687,98 | 0,0951 | 3.158 | 0,0747 | 0,5242 | 0,3411 | 0,5286 | 0,9194 | 0,5740 |
| **7** | `Labels` | 353,21 | 0,4442 | 1.400 | 0,0687 | 0,0502 | 1,0000 | 0,2343 | 1,0000 | 0,5217 |
| **8** | `Art` | 780,37 | 0,2407 | 3.000 | 0,0749 | 0,1109 | 0,6160 | 0,5022 | 0,9173 | 0,4690 |
| **9** | `Chairs` | 4.176,78 | 0,0810 | 2.356 | 0,1702 | 0,5937 | 0,3144 | 0,3944 | 0,4036 | 0,4579 |
| **10** | `Envelopes` | 77,48 | 0,4227 | 906 | 0,0803 | 0,0110 | 0,9594 | 0,1517 | 0,8551 | 0,4519 |
| **11** | `Tables` | 5.999,60 | -0,0856 | 1.241 | 0,2613 | 0,8528 | 0,0000 | 0,2077 | 0,2629 | 0,4312 |
| **12** | `Furnishings` | 2.079,28 | 0,1424 | 3.563 | 0,1383 | 0,2956 | 0,4304 | 0,5964 | 0,4964 | 0,4123 |
| **13** | `Fasteners` | 85,27 | 0,3140 | 914 | 0,0820 | 0,0121 | 0,7542 | 0,1530 | 0,8373 | 0,3996 |
| **14** | `Appliances` | 2.578,41 | 0,1687 | 1.729 | 0,1665 | 0,3665 | 0,4800 | 0,2894 | 0,4124 | 0,3946 |
| **15** | `Supplies` | 1.992,92 | -0,0255 | 647 | 0,0768 | 0,2833 | 0,1136 | 0,1083 | 0,8938 | 0,3644 |
| **16** | `Machines` | 4.425,58 | 0,0179 | 440 | 0,3061 | 0,6291 | 0,1954 | 0,0737 | 0,2244 | 0,3617 |
| **17** | **Bookcases** | 3.338,28 | -0,0302 | 868 | 0,2111 | 0,4745 | 0,1046 | 0,1453 | 0,3253 | **0,3105** |

Interpretasi substansial dari peringkat *baseline* menunjukkan keseimbangan kompensatoris metode SAW:
* **`Binders` (#1, $V_1 = 0{,}6761$)** unggul karena mencetak skor maksimal $1{,}0000$ sekaligus pada proyeksi penjualan (`7.035,11 USD`) dan kuantitas (`5.974` unit), sehingga mampu mengompensasi penalti diskon tinggi ($R_{C4} = 0{,}1845$).
* **`Paper` (#2, $0{,}6413$) dan `Accessories` (#3, $0{,}6235$)** menonjol sebagai produk berkinerja seimbang (*balanced performers*): margin tinggi ($43{,}39\%$ dan $25{,}05\%$), diskon minimal ($7{,}49\%$ dan $7{,}85\%$), serta volume terjual stabil.
* **`Copiers` (#4, $0{,}5858$)** meskipun hanya menjual `234` unit ($R_{C3} = 0{,}0392$), berhasil menembus Top-5 berkat proyeksi omzet tinggi (`4.822,27 USD`) dan margin profit `37,20%` ($R_{C2} = 0{,}8637$).
* **Posisi Kategori Merugi:** `Tables` bertahan di papan tengah (#11, $0{,}4312$) hanya karena proyeksi penjualannya sangat besar ($R_{C1} = 0{,}8528$), sedangkan `Supplies` (#15, $0{,}3644$) dan `Bookcases` (#17, $0{,}3105$) terpuruk di kelompok bawah karena kombinasi margin negatif dan volume rendah.

![Peringkat Final SAW Baseline](../outputs/figures/03_saw_final_ranking.png)
*Gambar 3. Peringkat prioritas baseline ke-17 sub-kategori berdasarkan skor preferensi akhir SAW ($V_i$).*

---

## 4. Validasi Sensitivitas Metodologis: Bobot Korelasi Objektif vs. *Equal Weights*

Untuk memvalidasi apakah penggunaan bobot objektif korelasi Pearson memberikan diferensiasi keputusan yang bermakna namun tetap konsisten dibandingkan skema bobot naif sama rata (*Equal Weights*, $W_j = 0{,}25$), dilakukan uji komparatif yang hasilnya tercantum pada **Tabel 5** dan **Gambar 4**.

**Tabel 5.** Perbandingan Peringkat SAW Bobot Korelasi Objektif vs. *Equal Weights* ($0{,}25$) *(Sumber: `outputs/tables/03b_saw_correlation_vs_equal_weights.csv`)*

| Sub-Category | Skor Korelasi | Rank Korelasi | Skor *Equal* | Rank *Equal* | Selisih Skor | Pergeseran Rank | Abs. Shift |
| :--- | ---: | :---: | ---: | :---: | ---: | :---: | :---: |
| `Binders` | 0,6761 | 1 | 0,6566 | 2 | $+0{,}0195$ | -1 | 1 |
| `Paper` | 0,6413 | 2 | 0,7438 | 1 | $-0{,}1025$ | +1 | 1 |
| `Accessories` | 0,6235 | 3 | 0,6293 | 3 | $-0{,}0058$ | 0 | 0 |
| `Copiers` | 0,5858 | 4 | 0,5032 | 8 | $+0{,}0826$ | -4 | 4 |
| `Phones` | 0,5774 | 5 | 0,5424 | 6 | $+0{,}0350$ | -1 | 1 |
| `Storage` | 0,5740 | 6 | 0,5783 | 4 | $-0{,}0043$ | +2 | 2 |
| `Labels` | 0,5217 | 7 | 0,5711 | 5 | $-0{,}0494$ | +2 | 2 |
| `Art` | 0,4690 | 8 | 0,5366 | 7 | $-0{,}0676$ | +1 | 1 |
| `Chairs` | 0,4579 | 9 | 0,4265 | 12 | $+0{,}0314$ | -3 | 3 |
| `Envelopes` | 0,4519 | 10 | 0,4943 | 9 | $-0{,}0424$ | +1 | 1 |
| `Tables` | 0,4312 | 11 | 0,3309 | 15 | $+0{,}1003$ | -4 | 4 |
| `Furnishings` | 0,4123 | 12 | 0,4547 | 10 | $-0{,}0424$ | +2 | 2 |
| `Fasteners` | 0,3996 | 13 | 0,4392 | 11 | $-0{,}0396$ | +2 | 2 |
| `Appliances` | 0,3946 | 14 | 0,3871 | 13 | $+0{,}0075$ | +1 | 1 |
| `Supplies` | 0,3644 | 15 | 0,3497 | 14 | $+0{,}0147$ | +1 | 1 |
| `Machines` | 0,3617 | 16 | 0,2806 | 16 | $+0{,}0811$ | 0 | 0 |
| `Bookcases` | 0,3105 | 17 | 0,2624 | 17 | $+0{,}0481$ | 0 | 0 |

Hasil uji asosiasi peringkat menunjukkan **Spearman $\rho = 0{,}9216$** ($p < 0{,}0001$) dan **Kendall's Tau $\tau = 0{,}7941$**, dengan rata-rata pergeseran absolut `1,53` posisi (maksimum `4` posisi) dan **Top-5 Overlap `3/5`** (`Binders`, `Paper`, dan `Accessories` konsisten di Top-3, sementara `Machines` #16 dan `Bookcases` #17 tidak berubah sama sekali). Perbedaan paling informatif terlihat pada `Copiers` (#4 $\rightarrow$ #8 pada *Equal Weights*) dan `Tables` (#11 $\rightarrow$ #15 pada *Equal Weights*): pembobotan korelasi objektif memberikan penghargaan lebih proporsional terhadap daya penggerak pendapatan masa depan (`Forecast_Sales`, $W_1 = 0{,}4029$ vs $0{,}2500$ pada *equal weights*), sementara skema *equal weights* cenderung menguntungkan produk beromzet kecil namun bermargin tinggi seperti `Labels` (#7 $\rightarrow$ #5) dan `Paper` (#2 $\rightarrow$ #1).

![Validasi SAW Bobot Korelasi vs Equal Weights](../outputs/figures/03b_saw_correlation_vs_equal.png)
*Gambar 4. Perbandingan skor dan peringkat SAW antara pembobotan objektif Korelasi Pearson dan Equal Weights (0,25).*
