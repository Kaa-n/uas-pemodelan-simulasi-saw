from src.preprocessing import run_preprocessing
from src.forecasting import run_forecasting
from src.correlation_weighting import compute_correlation_weights
from src.saw_ranking import compute_saw_ranking
from src.simulation import run_simulations
from src.config import ENTITY_COL


def main():
    print("=" * 72)
    print("PIPELINE UAS PEMODELAN & SIMULASI: EXPONENTIAL SMOOTHING + KORELASI + SAW")
    print("=" * 72)

    # Tahap 1 (Anggota 1): Preprocessing & Agregasi Deret Waktu
    monthly_sales, entity_summary = run_preprocessing()

    # Tahap 2 (Anggota 2): Peramalan Exponential Smoothing (17 Sub-Category)
    forecast_df = run_forecasting(monthly_sales, save_outputs=True)

    # Gabungkan hasil ramalan ke matriks keputusan
    decision_df = entity_summary.merge(
        forecast_df[[ENTITY_COL, "Forecast_Sales", "Best_Model", "RMSE", "sMAPE"]],
        on=ENTITY_COL,
    )

    # Tahap 3 (Anggota 3): Pembobotan Objektif Berbasis Korelasi Pearson
    weights_df = compute_correlation_weights(decision_df, save_outputs=True)

    # Tahap 4 (Anggota 4): Pemeringkatan Keputusan SAW
    baseline_saw = compute_saw_ranking(decision_df, weights_df, save_outputs=True)

    # Tahap 5 (Anggota 5): Simulasi What-If & Analisis Sensitivitas + Visualisasi
    run_simulations(monthly_sales, entity_summary, forecast_df, weights_df, decision_df, baseline_saw)

    print("=" * 72)
    print("EKSEKUSI SELESAI! Cek folder 'outputs/tables/' dan 'outputs/figures/'.")
    print("=" * 72)


if __name__ == "__main__":
    main()
