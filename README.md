# Pemodelan dan Simulasi Prioritas Sub-Category Produk Ritel
**Metode Hybrid: Exponential Smoothing + Korelasi Pearson + Simple Additive Weighting (SAW)**

Proyek Ujian Akhir Semester (UAS) Mata Kuliah **Pemodelan dan Simulasi** — Program Studi Informatika, FMIPA, Universitas Udayana.

## Pembagian Tugas Tim (5 Anggota)
| Anggota | Modul Kode | Tanggung Jawab Utama |
| :--- | :--- | :--- |
| **Anggota 1** | `src/config.py`, `src/preprocessing.py` | Audit dataset (statistik deskriptif & outlier IQR), validasi matriks 17 Sub-Category × 48 bulan (`2014-01` s.d. `2017-12`), agregasi fitur |
| **Anggota 2** | `src/forecasting.py` | Evaluasi *out-of-sample* (36 bulan train / 12 bulan test) untuk SES, Holt Linear, & Holt-Winters Seasonal, metrik RMSE/MAE/sMAPE, & grafik proyeksi |
| **Anggota 3** | `src/correlation_weighting.py` | Korelasi Pearson & Spearman terhadap `Total_Sales`, matriks korelasi antar-kriteria & VIF, serta normalisasi bobot objektif ($\sum W_j = 1{,}0$) |
| **Anggota 4** | `src/saw_ranking.py` | Normalisasi SAW (*Benefit/Cost*) dengan pergeseran linier aman untuk margin negatif, skor preferensi $V_i$, & perbandingan *Equal Weights* |
| **Anggota 5** | `src/simulation.py`, `main.py`, `tests/test_pipeline.py` | Integrasi pipeline, simulasi *what-if* (Skenario A: $\alpha$, Skenario B: bobot $\pm 15\%$ & mode kebijakan, Skenario C: diskon $-25\%$), grafik 300 DPI, & *unit tests* |

## Struktur Luaran Utama
* `data/processed/` — 5 dataset terproses (`monthly_sales_by_subcategory.csv`, `subcategory_summary_features.csv`, `forecast_results.csv`, `correlation_weights.csv`, `saw_ranking_baseline.csv`).
* `outputs/tables/` — 13 tabel analisis siap kutip (`00_*` s.d. `07_*`).
* `outputs/figures/` — 8 grafik beresolusi 300 DPI (`01_*` s.d. `05_*`).
* `report/` — Laporan akademik lengkap (`LAPORAN_UAS.md`) dan panduan pembagian tim (`HANDOVER_ANGGOTA.md`).

## Cara Menjalankan di Terminal
```bash
# 1. Buat & aktifkan virtual environment
python -m venv .venv
# source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate           # Windows

# 2. Install dependensi
pip install -r requirements.txt

# 3. Jalankan seluruh pipeline end-to-end
python main.py

# 4. Jalankan seluruh unit test (12 test)
python -m unittest discover -s tests -v
pytest -v
```

## GUI Interaktif Streamlit

Jalankan dari folder utama proyek setelah memasang dependensi:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Buka http://localhost:8501. GUI menyediakan ringkasan penjualan, evaluasi
peramalan per produk, rincian korelasi dan perhitungan SAW, serta simulasi
alpha SES, bobot manual/rata, dan pengurangan diskon dengan opsi dampak margin.
Grafik mendukung hover/zoom dan tabel hasil dapat diunduh sebagai CSV.

Analisis dihitung dari dataset mentah dan disimpan dalam cache. Gunakan
**Hitung ulang analisis** untuk menyegarkan hasil. Skenario GUI tidak menimpa
CSV/grafik pipeline; `python main.py` tetap digunakan untuk menghasilkan
seluruh artefak laporan. Periode proyeksi adalah Januari 2018, berdasarkan
riwayat Januari 2014–Desember 2017. Simulasi margin mengasumsikan volume dan
biaya tetap. Bobot baseline tidak dihitung ulang ketika alpha/diskon berubah.
