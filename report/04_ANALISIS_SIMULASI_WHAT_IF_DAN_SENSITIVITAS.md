# Analisis Simulasi *What-If*, Uji Sensitivitas Parameter, dan Intervensi Kebijakan Bisnis

**Dokumen Teknis:** Analisis Luaran Tahap 4 (`src/simulation.py`)  
**Sumber Data Rujukan:** `outputs/tables/04_sim_alpha_sensitivity.csv`, `05_sim_weight_sensitivity.csv`, `06_sim_discount_intervention.csv`, `07_sim_summary_spearman.csv`, serta grafik `04_sensitivity_simulation.png` dan `05_discount_intervention_simulation.png`

---

## 1. Ikhtisar Eksperimen Simulasi dan Metrik Stabilitas Peringkat

Tahap simulasi merupakan inti evaluasi dinamika sistem untuk menguji seberapa tangguh (*robust*) peringkat prioritas *baseline* ketika parameter model maupun kebijakan operasional perusahaan diubah. Seluruh sembilan varian eksperimen dievaluasi terhadap peringkat *baseline* menggunakan **Spearman Rank Correlation ($\rho$)**, rata-rata pergeseran peringkat absolut (*Mean Abs. Shift*), pergeseran maksimum (*Max Abs. Shift*), serta konsistensi komposisi **Top-1** dan **Top-5 Overlap**. Ringkasan komprehensif seluruh skenario disajikan pada **Tabel 1**.

**Tabel 1.** Rekapitulasi Stabilitas Peringkat Seluruh Skenario Simulasi Terhadap *Baseline* *(Sumber: `outputs/tables/07_sim_summary_spearman.csv`)*

| Skenario Simulasi | Spearman $\rho$ | $p$-value | Mean Abs. Shift | Max Abs. Shift | Top-1 | Sama dengan Baseline? | Top-5 Overlap |
| :--- | ---: | ---: | ---: | ---: | :--- | :---: | :---: |
| **Skenario A:** SES $\alpha = 0{,}2$ | 0,8701 | 0,000006 | 1,76 | 6 | `Phones` | Tidak | 3/5 |
| **Skenario A:** SES $\alpha = 0{,}5$ | 0,8456 | 0,000019 | 1,88 | 7 | `Paper` | Tidak | 3/5 |
| **Skenario A:** SES $\alpha = 0{,}8$ | 0,7990 | 0,000119 | 2,00 | 9 | `Paper` | Tidak | 3/5 |
| **Skenario B:** Boost Top-Crit $+15\%$ | 0,7353 | 0,000770 | 2,82 | 7 | `Binders` | Ya | 4/5 |
| **Skenario B:** Reduce Top-Crit $-15\%$ | 0,8701 | 0,000006 | 2,00 | 4 | `Paper` | Tidak | 3/5 |
| **Skenario B:** Mode Ekspansi Volume | 0,8554 | 0,000012 | 2,24 | 4 | `Binders` | Ya | 4/5 |
| **Skenario B:** Mode Efisiensi Margin | 0,8627 | 0,000008 | 1,88 | 6 | `Paper` | Tidak | 3/5 |
| **Skenario C1:** Diskon $-25\%$ (Ceteris Paribus) | **0,9779** | 0,000000 | 0,59 | 2 | `Binders` | Ya | **5/5** |
| **Skenario C2:** Diskon $-25\%$ + Pemulihan Margin | **0,9755** | 0,000000 | 0,59 | 3 | `Binders` | Ya | **5/5** |

---

## 2. Skenario A: Analisis Sensitivitas Parameter Pemulusan ($\alpha \in \{0{,}2; 0{,}5; 0{,}8\}$)

Pada Skenario A, model adaptif per sub-kategori digantikan dengan SES seragam pada nilai $\alpha = 0{,}2$ (pemulusan sangat lambat/konservatif), $\alpha = 0{,}5$ (moderat), dan $\alpha = 0{,}8$ (sangat reaktif terhadap bulan terakhir). Rincian pergeseran skor dan peringkat seluruh 17 sub-kategori ditampilkan pada **Tabel 2**.

**Tabel 2.** Sensitivitas Peringkat SAW Terhadap Variasi Parameter SES $\alpha$ *(Sumber: `outputs/tables/04_sim_alpha_sensitivity.csv`)*

| Sub-Category | Base Rank (Score) | $\alpha=0{,}2$ Rank (Score) | Shift ($\alpha=0{,}2$) | $\alpha=0{,}5$ Rank (Score) | Shift ($\alpha=0{,}5$) | $\alpha=0{,}8$ Rank (Score) | Shift ($\alpha=0{,}8$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Binders` | 1 (0,6761) | 7 (0,5435) | -6 | 8 (0,4834) | -7 | 10 (0,4359) | -9 |
| `Paper` | 2 (0,6413) | 2 (0,6644) | 0 | 1 (0,6624) | +1 | 1 (0,6610) | +1 |
| `Accessories` | 3 (0,6235) | 4 (0,6449) | -1 | 5 (0,6061) | -2 | 4 (0,5722) | -1 |
| `Copiers` | 4 (0,5858) | 6 (0,5490) | -2 | 6 (0,5525) | -2 | 6 (0,5221) | -2 |
| `Phones` | 5 (0,5774) | 1 (0,6734) | +4 | 3 (0,6220) | +2 | 5 (0,5603) | 0 |
| `Storage` | 6 (0,5740) | 3 (0,6462) | +3 | 2 (0,6519) | +4 | 2 (0,6476) | +4 |
| `Labels` | 7 (0,5217) | 8 (0,5152) | -1 | 7 (0,5108) | 0 | 7 (0,5090) | 0 |
| `Art` | 8 (0,4690) | 10 (0,4572) | -2 | 10 (0,4538) | -2 | 9 (0,4503) | -1 |
| `Chairs` | 9 (0,4579) | 5 (0,6216) | +4 | 4 (0,6216) | +5 | 3 (0,6216) | +6 |
| `Envelopes` | 10 (0,4519) | 9 (0,4611) | +1 | 9 (0,4604) | +1 | 8 (0,4594) | +2 |
| `Tables` | 11 (0,4312) | 14 (0,3744) | -3 | 14 (0,3850) | -3 | 14 (0,3523) | -3 |
| `Furnishings` | 12 (0,4123) | 12 (0,4186) | 0 | 12 (0,4221) | 0 | 12 (0,4149) | 0 |
| `Fasteners` | 13 (0,3996) | 13 (0,3987) | 0 | 13 (0,3991) | 0 | 13 (0,3992) | 0 |
| `Appliances` | 14 (0,3946) | 11 (0,4187) | +3 | 11 (0,4246) | +3 | 11 (0,4247) | +3 |
| `Supplies` | 15 (0,3644) | 15 (0,3031) | 0 | 15 (0,3032) | 0 | 15 (0,3100) | 0 |
| `Machines` | 16 (0,3617) | 16 (0,2783) | 0 | 16 (0,2540) | 0 | 17 (0,1952) | -1 |
| `Bookcases` | 17 (0,3105) | 17 (0,2305) | 0 | 17 (0,2167) | 0 | 16 (0,2138) | +1 |

**Interpretasi Temuan Skenario A:**
1. **Degradasi Monotonik Stabilitas Seiring Kenaikan $\alpha$:** Korelasi peringkat Spearman menurun dari `0,8701` ($\alpha=0{,}2$) menjadi `0,8456` ($\alpha=0{,}5$) dan `0,7990` ($\alpha=0{,}8$), sementara rata-rata pergeseran meningkat dari `1,76` menjadi `2,00` posisi. Parameter $\alpha$ tinggi terlalu reaktif terhadap fluktuasi satu bulan terakhir (`2017-12`).
2. **Pergeseran Ekstrem pada `Binders` dan `Chairs`:** `Binders` mengalami penurunan tajam (`-6`, `-7`, hingga `-9` posisi dari #1 ke #10) karena pada skenario SES murni, nilai proyeksinya tidak lagi mendominasi jauh atas `Chairs` dan `Phones`—sehingga `Chairs` melesat naik dari #9 ke #5/#4/#3 (dengan skor konstan `0,6216` karena pada seluruh $\alpha$ nilai proyeksinya menjadi maksimum/dekat maksimum relatif terhadap kelompok).
3. **Ketahanan Kelompok Bawah dan Menengah:** Posisi `Furnishings` (#12), `Fasteners` (#13), dan `Supplies` (#15) sama sekali tidak bergeser (`shift = 0`) di ketiga nilai $\alpha$, membuktikan stabilitas struktur kategori papan bawah.

---

## 3. Skenario B: Pergeseran Bobot ($\pm 15\%$) dan Mode Kebijakan Strategis

Skenario B menguji dampak pergeseran prioritas manajerial melalui empat konfigurasi bobot: penguatan kriteria terberat `Forecast_Sales` (`+15%`), pelemahan `Forecast_Sales` (`-15%`), *Mode Ekspansi Volume* (menguatkan `Forecast_Sales` & `Total_Quantity`), dan *Mode Efisiensi Margin* (menguatkan `Profit_Margin` & `Avg_Discount`). Hasil lengkap disajikan pada **Tabel 3** dan **Gambar 1**.

**Tabel 3.** Sensitivitas Skor dan Peringkat SAW Terhadap Pergeseran Bobot dan Mode Kebijakan *(Sumber: `outputs/tables/05_sim_weight_sensitivity.csv`)*

| Sub-Category | Base Rank | Boost $+15\%$ Rank (Score) | Shift | Reduce $-15\%$ Rank (Score) | Shift | Ekspansi Volume Rank (Score) | Shift | Efisiensi Margin Rank (Score) | Shift |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Binders` | 1 | 1 (0,7575) | 0 | 4 (0,5947) | -3 | 1 (0,7791) | 0 | 7 (0,5731) | -6 |
| `Paper` | 2 | 7 (0,5331) | -5 | 1 (0,7494) | +1 | 4 (0,5797) | -2 | 1 (0,7028) | +1 |
| `Accessories` | 3 | 4 (0,5948) | -1 | 2 (0,6522) | +1 | 3 (0,5858) | 0 | 2 (0,6612) | +1 |
| `Copiers` | 4 | 3 (0,6109) | +1 | 7 (0,5608) | -3 | 6 (0,5436) | -2 | 4 (0,6280) | 0 |
| `Phones` | 5 | 2 (0,6228) | +3 | 9 (0,5320) | -4 | 2 (0,6110) | +3 | 8 (0,5438) | -3 |
| `Storage` | 6 | 5 (0,5615) | +1 | 5 (0,5865) | +1 | 5 (0,5584) | +1 | 5 (0,5896) | +1 |
| `Labels` | 7 | 10 (0,4033) | -3 | 3 (0,6401) | +4 | 11 (0,3930) | -4 | 3 (0,6503) | +4 |
| `Art` | 8 | 13 (0,3790) | -5 | 8 (0,5589) | 0 | 10 (0,4000) | -2 | 9 (0,5380) | -1 |
| `Chairs` | 9 | 8 (0,4920) | +1 | 12 (0,4237) | -3 | 8 (0,4781) | +1 | 11 (0,4376) | -2 |
| `Envelopes` | 10 | 16 (0,3412) | -6 | 6 (0,5627) | +4 | 14 (0,3280) | -4 | 6 (0,5758) | +4 |
| `Tables` | 11 | 6 (0,5371) | +5 | 15 (0,3253) | -4 | 7 (0,4911) | +4 | 15 (0,3714) | -4 |
| `Furnishings` | 12 | 12 (0,3830) | 0 | 11 (0,4416) | +1 | 9 (0,4097) | +3 | 12 (0,4149) | 0 |
| `Fasteners` | 13 | 17 (0,3023) | -4 | 10 (0,4970) | +3 | 17 (0,2927) | -4 | 10 (0,5066) | +3 |
| `Appliances` | 14 | 11 (0,3876) | +3 | 13 (0,4017) | +1 | 13 (0,3769) | +1 | 13 (0,4123) | +1 |
| `Supplies` | 15 | 15 (0,3440) | 0 | 14 (0,3848) | +1 | 16 (0,3182) | -1 | 14 (0,4106) | +1 |
| `Machines` | 16 | 9 (0,4289) | +7 | 16 (0,2946) | 0 | 12 (0,3829) | +4 | 16 (0,3405) | 0 |
| `Bookcases` | 17 | 14 (0,3517) | +3 | 17 (0,2693) | 0 | 15 (0,3248) | +2 | 17 (0,2963) | 0 |

**Interpretasi Temuan Skenario B:**
1. **Bifurkasi Kebijakan (`Binders` vs. `Paper`):** Skenario B secara jelas membagi prioritas ritel menjadi dua rezim strategis:
   * Ketika fokus diarahkan pada **pertumbuhan omzet/volume** (*Boost $+15\%$*, $\rho = 0{,}7353$; *Mode Ekspansi Volume*, $\rho = 0{,}8554$), **`Binders`** mempertahankan peringkat **#1** (`0,7575` dan `0,7791`) dengan `Phones` melesat ke **#2**, sedangkan `Tables` (+5/+4 posisi) dan `Machines` (+7/+4 posisi) terdorong naik meskipun bermargin tipis/rugi.
   * Sebaliknya, ketika kebijakan digeser ke **profitabilitas & efisiensi diskon** (*Reduce $-15\%$*, $\rho = 0{,}8701$; *Mode Efisiensi Margin*, $\rho = 0{,}8627$), **`Paper`** mengambil alih peringkat **#1** (`0,7494` dan `0,7028`), diikuti **`Accessories`** di **#2**, serta **`Labels`** naik ke **#3** (+4 posisi) dan **`Envelopes`** ke **#6** (+4 posisi). Sementara `Binders` turun ke #4 dan #7 akibat penalti diskon `37,23%`.
2. **Stabilitas *All-Weather* pada `Storage` dan `Accessories`:** `Storage` menempati posisi **#5** pada keempat skenario bobot (dari #6 di baseline), sedangkan `Accessories` selalu berada di **#2–#4**, menjadikannya kandidat portofolio yang paling tahan terhadap perubahan arah strategi perusahaan.

![Simulasi Sensitivitas Bobot Skenario B](../outputs/figures/04_sensitivity_simulation.png)
*Gambar 1. Perbandingan skor preferensi SAW Top-8 sub-kategori di bawah empat skenario pergeseran bobot.*

---

## 4. Skenario C: Simulasi Kebijakan Pengurangan Diskon $-25\%$ pada Sub-Kategori Merugi

Skenario C mensimulasikan intervensi manajerial terarah: memangkas rata-rata diskon sebesar **25%** ($d' = 0{,}75 d$) secara eksklusif pada tiga sub-kategori berprofit negatif (`Tables`, `Supplies`, `Bookcases`). Evaluasi dijalankan dalam dua formulasi: **C1 (*Ceteris Paribus*)** yang hanya menurunkan komponen biaya `Avg_Discount`, dan **C2 (*Dengan Pemulihan Margin Akuntansi*)** yang memperhitungkan kenaikan realisasi pendapatan bersih $S' = S \cdot \frac{1 - d'}{1 - d}$ pada volume unit tetap sehingga memperbaiki profit dan margin. Hasil seluruh 17 entitas dirangkum pada **Tabel 4** dan **Gambar 2**.

**Tabel 4.** Hasil Simulasi Intervensi Diskon $-25\%$ pada Tiga Sub-Kategori Merugi *(Sumber: `outputs/tables/06_sim_discount_intervention.csv`)*

| Sub-Category | Target? | Margin Awal | Diskon Awal | Diskon Baru | Margin C2 | Base Score (Rank) | C1 Score (Rank) | Shift C1 | C2 Score (Rank) | Shift C2 |
| :--- | :---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: |
| `Binders` | Tidak | 0,1486 | 0,3723 | 0,3723 | 0,1486 | 0,6761 (1) | 0,6691 (1) | 0 | 0,6452 (1) | 0 |
| `Paper` | Tidak | 0,4339 | 0,0749 | 0,0749 | 0,4339 | 0,6413 (2) | 0,6066 (2) | 0 | 0,6058 (2) | 0 |
| `Accessories` | Tidak | 0,2505 | 0,0785 | 0,0785 | 0,2505 | 0,6235 (3) | 0,5904 (3) | 0 | 0,5748 (3) | 0 |
| `Copiers` | Tidak | 0,3720 | 0,1618 | 0,1618 | 0,3720 | 0,5858 (4) | 0,5698 (4) | 0 | 0,5640 (4) | 0 |
| `Phones` | Tidak | 0,1349 | 0,1546 | 0,1546 | 0,1349 | 0,5774 (5) | 0,5606 (5) | 0 | 0,5356 (5) | 0 |
| `Storage` | Tidak | 0,0951 | 0,0747 | 0,0747 | 0,0951 | 0,5740 (6) | 0,5393 (6) | 0 | 0,5110 (6) | 0 |
| `Labels` | Tidak | 0,4442 | 0,0687 | 0,0687 | 0,4442 | 0,5217 (7) | 0,4839 (7) | 0 | 0,4839 (7) | 0 |
| `Art` | Tidak | 0,2407 | 0,0749 | 0,0749 | 0,2407 | 0,4690 (8) | 0,4344 (10) | -2 | 0,4179 (9) | -1 |
| `Chairs` | Tidak | 0,0810 | 0,1702 | 0,1702 | 0,0810 | 0,4579 (9) | 0,4426 (8) | +1 | 0,4132 (11) | -2 |
| `Envelopes` | Tidak | 0,4227 | 0,0803 | 0,0803 | 0,4227 | 0,4519 (10) | 0,4197 (11) | -1 | 0,4179 (10) | 0 |
| **`Tables`** | **Ya** | **-0,0856** | **0,2613** | **0,1960** | **+0,0026** | **0,4312 (11)** | **0,4386 (9)** | **+2** | **0,4423 (8)** | **+3** |
| `Furnishings` | Tidak | 0,1424 | 0,1383 | 0,1383 | 0,1424 | 0,4123 (12) | 0,3936 (12) | 0 | 0,3691 (12) | 0 |
| `Fasteners` | Tidak | 0,3140 | 0,0820 | 0,0820 | 0,3140 | 0,3996 (13) | 0,3680 (15) | -2 | 0,3575 (14) | -1 |
| `Appliances` | Tidak | 0,1687 | 0,1665 | 0,1665 | 0,1687 | 0,3946 (14) | 0,3790 (14) | 0 | 0,3567 (15) | -1 |
| **`Supplies`** | **Ya** | **-0,0255** | **0,0768** | **0,0576** | **-0,0046** | **0,3644 (15)** | **0,3893 (13)** | **+2** | **0,3624 (13)** | **+2** |
| `Machines` | Tidak | 0,0179 | 0,3061 | 0,3061 | 0,0179 | 0,3617 (16) | 0,3533 (16) | 0 | 0,3187 (16) | 0 |
| **`Bookcases`** | **Ya** | **-0,0302** | **0,2111** | **0,1584** | **+0,0344** | **0,3105 (17)** | **0,3196 (17)** | **0** | **0,3154 (17)** | **0** |

### 4.1 Interpretasi Matematis dan Implikasi Manajerial Skenario C
1. **Stabilitas Ekosistem Prioritas (Peringkat #1–#7 Tetap Utuh):** Intervensi diskon pada tiga kategori bermasalah menghasilkan korelasi peringkat tertinggi dari seluruh simulasi: **$\rho = 0{,}9779$ (C1)** dan **$\rho = 0{,}9755$ (C2)**, dengan **Top-5 Overlap `5/5`** dan posisi #1 s.d. #7 tidak bergeser satu tingkat pun. Hal ini membuktikan kebijakan pemulihan margin dapat dilakukan tanpa mendisrupsi prioritas lini produk utama.
2. **Pembalikan Kerugian `Tables` dan `Bookcases`:**
   * Pada **`Tables`**, pemotongan diskon 25% (dari `26,13%` menjadi `19,60%`) di bawah skenario C2 menaikkan `Profit_Margin` dari **`-8,56%` menjadi positif `+0,26%`** (mencapai titik impas menguntungkan). Skor SAW meningkat dari `0,4312` menjadi `0,4386` (C1, naik **+2 peringkat** ke #9) dan `0,4423` (C2, naik **+3 peringkat** ke #8, menyalip `Chairs`, `Art`, dan `Envelopes`).
   * Pada **`Bookcases`**, pemotongan diskon 25% (dari `21,11%` menjadi `15,84%`) membalikkan `Profit_Margin` dari **`-3,02%` menjadi `+3,44%`** dengan peningkatan skor SAW dari `0,3105` menjadi `0,3196` (C1) dan `0,3154` (C2), walaupun posisinya tetap di #17 karena keterbatasan kuantitas terjual (`868` unit).
3. **Efek Pergeseran Titik Nol Matematis pada `Supplies`:** Pada **`Supplies`**, pemotongan diskon dari `7,68%` ke `5,76%` menaikkan peringkatnya **+2 posisi** (dari #15 ke #13) pada C1 dan C2, serta memperbaiki margin dari `-2,55%` menuju mendekati titik impas (`-0,46%`). Menarik untuk dicatat bahwa skor C1 `Supplies` (`0,3893`) tampak lebih tinggi daripada skor C2 (`0,3624`): hal ini terjadi karena pada C1 `Supplies` (`5,76%`) menjadi nilai minimum baru `Avg_Discount` ($R_{C4}=1{,}0$), sementara pada C2 keberhasilan `Tables` dan `Bookcases` menjadi margin positif menggeser nilai minimum global `Profit_Margin` dari `-0,0856` (`Tables`) menjadi `-0,0046` (`Supplies`), sehingga nilai ternormalisasi $R_{C2}$ milik `Supplies` menjadi `0,0000` meskipun kinerjanya membaik secara absolut.

![Simulasi Intervensi Diskon Skenario C](../outputs/figures/05_discount_intervention_simulation.png)
*Gambar 2. Perubahan skor preferensi SAW (kiri) dan pergeseran peringkat (kanan) akibat pengurangan diskon 25% pada Tables, Supplies, dan Bookcases.*
