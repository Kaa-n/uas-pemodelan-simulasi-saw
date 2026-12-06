# Pemodelan dan Simulasi Prioritas Sub-Category Produk Ritel
**Metode Hybrid: Exponential Smoothing + Korelasi Pearson + Simple Additive Weighting (SAW)**

Proyek Ujian Akhir Semester (UAS) Mata Kuliah **Pemodelan dan Simulasi** — Program Studi Informatika, FMIPA, Universitas Udayana.

## Pembagian Tugas Tim (5 Anggota)
| Anggota | Modul Kode | Tanggung Jawab Utama |
| :--- | :--- | :--- |
| **Anggota 1** | `src/preprocessing.py` | Pembersihan data, validasi 48 periode bulanan, agregasi matriks 17 Sub-Category |
| **Anggota 2** | `src/forecasting.py` | Pemodelan runtun waktu (*Single Exponential Smoothing* & *Holt Linear*), evaluasi RMSE/MAE/sMAPE |
| **Anggota 3** | `src/correlation_weighting.py` | Uji korelasi Pearson terhadap `Total_Profit` dan normalisasi bobot objektif kriteria |
| **Anggota 4** | `src/saw_ranking.py` | Normalisasi matriks *benefit/cost* dan perhitungan skor preferensi SAW ($V_i$) |
| **Anggota 5** | `src/simulation.py` | Simulasi skenario *what-if* (variasi $\alpha$ & pergeseran bobot $\pm 15\%$) serta visualisasi grafik |

## Cara Menjalankan di Terminal
```bash
# 1. Buat & aktifkan virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate       # Windows

# 2. Install dependensi
pip install -r requirements.txt

# 3. Jalankan seluruh pipeline
python main.py

# 4. Jalankan unit test
pytest
```
