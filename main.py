from src.config import ENTITY_COL
from src.correlation_weighting import compute_correlation_weights
from src.forecasting import run_forecasting
from src.preprocessing import run_preprocessing
from src.saw_ranking import compare_correlation_vs_equal_weights, compute_saw_ranking
from src.simulation import run_simulations


def main() -> None:
    """Menjalankan pipeline end-to-end pemodelan dan simulasi prioritas produk ritel."""
    print("=" * 76)
    print("PIPELINE UAS PEMODELAN & SIMULASI: EXPONENTIAL SMOOTHING + KORELASI + SAW")
    print("=" * 76)

    # Tahap 0 (Anggota 1): Audit Data, Preprocessing & Agregasi Deret Waktu 17x48
    monthly_sales, entity_summary = run_preprocessing()

    # Tahap 1 (Anggota 2): Peramalan Exponential Smoothing (SES, Holt, Holt-Winters)
    forecast_df = run_forecasting(monthly_sales, save_outputs=True)

    # Gabungkan hasil ramalan ke matriks keputusan berdasarkan kunci Sub-Category
    decision_df = entity_summary.merge(
        forecast_df[[ENTITY_COL, "Forecast_Sales", "Best_Model", "Best_Alpha", "RMSE", "MAE", "sMAPE"]],
        on=ENTITY_COL,
    )

    # Tahap 2 (Anggota 3): Pembobotan Objektif Korelasi Pearson, Spearman & Multikolinearitas
    weights_df = compute_correlation_weights(decision_df, save_outputs=True)

    # Tahap 3 (Anggota 4): Pemeringkatan SAW & Validasi Sensitivitas Equal Weights
    baseline_saw = compute_saw_ranking(decision_df, weights_df, save_outputs=True)
    compare_correlation_vs_equal_weights(
        decision_df, weights_df, baseline_saw=baseline_saw, save_outputs=True
    )

    # Tahap 4 (Anggota 5): Simulasi What-If (Skenario A, B, C) & Visualisasi 300 DPI
    run_simulations(
        monthly_sales, entity_summary, forecast_df, weights_df, decision_df, baseline_saw
    )

    print("=" * 76)
    print("EKSEKUSI SELESAI! Cek folder 'data/processed/', 'outputs/tables/', & 'outputs/figures/'.")
    print("=" * 76)


if __name__ == "__main__":
    main()
