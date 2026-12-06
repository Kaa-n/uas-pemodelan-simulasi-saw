from pathlib import Path
import warnings
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing, Holt

from src.config import (
    FIGURE_DPI,
    FIGURES_DIR,
    PROCESSED_DIR,
    SEASONAL_PERIODS,
    SES_ALPHA_GRID,
    SES_INIT_WINDOW,
    SMAPE_EPSILON,
    TABLES_DIR,
    TEST_HORIZON_MONTHS,
)


def compute_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    """
    Menghitung metrik evaluasi akurasi peramalan: MAE, RMSE, dan sMAPE.
    Menggunakan penjaga pembagi nol epsilon = 1e-9 pada sMAPE agar aman
    terhadap bulan dengan nilai aktual 0 (RULLES.md Bagian 3.2).
    """
    actual_arr = np.asarray(actual, dtype=float)
    pred_arr = np.asarray(predicted, dtype=float)

    mae = float(np.mean(np.abs(actual_arr - pred_arr)))
    rmse = float(np.sqrt(np.mean((actual_arr - pred_arr) ** 2)))
    denom = ((np.abs(actual_arr) + np.abs(pred_arr)) / 2.0) + SMAPE_EPSILON
    smape = float(100.0 * np.mean(np.abs(pred_arr - actual_arr) / denom))

    return {
        "MAE": round(mae, 2),
        "RMSE": round(rmse, 2),
        "sMAPE": round(smape, 2),
    }


def single_exponential_smoothing(
    series: np.ndarray, alpha: float, steps: int = 1
) -> tuple[np.ndarray, np.ndarray]:
    """
    Implementasi rekursif eksplisit Single Exponential Smoothing (SES):
        F_{t+1} = alpha * A_t + (1 - alpha) * F_t
    Inisialisasi F_1 = A_1 jika A_1 > 0, atau rata-rata 3 periode awal jika A_1 == 0.
    """
    y = np.asarray(series, dtype=float)
    n = len(y)
    if n == 0:
        raise ValueError("Deret waktu tidak boleh kosong.")

    if y[0] > 0.0:
        f_t = float(y[0])
    else:
        init_window = min(SES_INIT_WINDOW, n)
        init_mean = float(np.mean(y[:init_window]))
        f_t = init_mean if init_mean > 0.0 else float(np.mean(y))

    fitted = np.zeros(n, dtype=float)
    for t in range(n):
        fitted[t] = f_t
        f_t = alpha * float(y[t]) + (1.0 - alpha) * f_t

    forecast_val = max(0.0, float(f_t))
    forecasts = np.full(steps, forecast_val, dtype=float)
    return fitted, forecasts


def _fit_holt_linear_predictions(
    train: np.ndarray, full: np.ndarray, horizon: int
) -> tuple[np.ndarray, float, float]:
    """Melatih Holt's Linear Trend pada train dan full series secara aman."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model_train = Holt(train, initialization_method="estimated").fit(optimized=True)
        test_preds = np.maximum(0.0, np.asarray(model_train.forecast(horizon), dtype=float))

        model_full = Holt(full, initialization_method="estimated").fit(optimized=True)
        next_fc = max(0.0, float(model_full.forecast(1)[0]))
        alpha_est = round(float(model_full.params.get("smoothing_level", 0.3)), 4)
    return test_preds, next_fc, alpha_est


def _fit_holt_winters_predictions(
    train: np.ndarray, full: np.ndarray, horizon: int, seasonal_periods: int = SEASONAL_PERIODS
) -> tuple[np.ndarray, float, float]:
    """Melatih Holt-Winters Additive Seasonal pada train dan full series."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model_train = ExponentialSmoothing(
            train,
            trend="add",
            seasonal="add",
            seasonal_periods=seasonal_periods,
            initialization_method="estimated",
        ).fit(optimized=True)
        test_preds = np.maximum(0.0, np.asarray(model_train.forecast(horizon), dtype=float))

        model_full = ExponentialSmoothing(
            full,
            trend="add",
            seasonal="add",
            seasonal_periods=seasonal_periods,
            initialization_method="estimated",
        ).fit(optimized=True)
        next_fc = max(0.0, float(model_full.forecast(1)[0]))
        alpha_est = round(float(model_full.params.get("smoothing_level", 0.3)), 4)
    return test_preds, next_fc, alpha_est


def fit_best_exponential_smoothing(
    series: pd.Series,
    fixed_alpha: float | None = None,
    return_test_preds: bool = False,
) -> dict:
    """
    Memilih model Exponential Smoothing terbaik di antara:
      1. Single Exponential Smoothing (SES) dengan grid alpha [0.1..0.9]
      2. Holt's Linear Trend
      3. Holt-Winters Additive Seasonal (periode = 12 bulan)
    Evaluasi dilakukan pada 12 bulan terakhir (2017-01 s.d. 2017-12) dengan
    pelatihan eksklusif pada 36 bulan pertama (2014-01 s.d. 2016-12), lalu model
    terbaik dilatih ulang pada seluruh 48 bulan untuk memproyeksikan bulan ke-49.
    """
    y = series.values.astype(float)
    horizon = min(TEST_HORIZON_MONTHS, max(1, len(y) // 4))
    train, test = y[:-horizon], y[-horizon:]

    if fixed_alpha is not None:
        _, preds_test = single_exponential_smoothing(train, alpha=fixed_alpha, steps=horizon)
        metrics = compute_metrics(test, preds_test)
        _, next_fc = single_exponential_smoothing(y, alpha=fixed_alpha, steps=1)
        result = {
            "Best_Model": f"SES (alpha={fixed_alpha})",
            "Best_Alpha": float(fixed_alpha),
            "Forecast_Sales": round(float(next_fc[0]), 2),
            "SES_RMSE": metrics["RMSE"],
            "Holt_Linear_RMSE": np.nan,
            "Holt_Winters_RMSE": np.nan,
            **metrics,
        }
        if return_test_preds:
            result["_test_preds"] = preds_test
        return result

    best_result: dict | None = None
    best_rmse = float("inf")
    best_test_preds = np.zeros(horizon, dtype=float)

    # 1. Kandidat SES (grid alpha 0.1 s.d. 0.9)
    ses_best_rmse = float("inf")
    for alpha in SES_ALPHA_GRID:
        _, preds_ses = single_exponential_smoothing(train, alpha=alpha, steps=horizon)
        metrics_ses = compute_metrics(test, preds_ses)
        if metrics_ses["RMSE"] < ses_best_rmse:
            ses_best_rmse = metrics_ses["RMSE"]
        if metrics_ses["RMSE"] < best_rmse:
            best_rmse = metrics_ses["RMSE"]
            _, full_fc = single_exponential_smoothing(y, alpha=alpha, steps=1)
            best_test_preds = preds_ses
            best_result = {
                "Best_Model": f"SES (alpha={alpha})",
                "Best_Alpha": float(alpha),
                "Forecast_Sales": round(float(full_fc[0]), 2),
                **metrics_ses,
            }

    # 2. Kandidat Holt's Linear Trend
    holt_rmse = np.nan
    try:
        preds_holt, fc_holt, alpha_holt = _fit_holt_linear_predictions(train, y, horizon)
        metrics_holt = compute_metrics(test, preds_holt)
        holt_rmse = metrics_holt["RMSE"]
        if metrics_holt["RMSE"] < best_rmse:
            best_rmse = metrics_holt["RMSE"]
            best_test_preds = preds_holt
            best_result = {
                "Best_Model": "Holt Linear",
                "Best_Alpha": alpha_holt,
                "Forecast_Sales": round(fc_holt, 2),
                **metrics_holt,
            }
    except Exception:
        pass

    # 3. Kandidat Holt-Winters Additive Seasonal (butuh minimal 2 siklus musiman)
    hw_rmse = np.nan
    if len(train) >= 2 * SEASONAL_PERIODS:
        try:
            preds_hw, fc_hw, alpha_hw = _fit_holt_winters_predictions(train, y, horizon)
            metrics_hw = compute_metrics(test, preds_hw)
            hw_rmse = metrics_hw["RMSE"]
            if metrics_hw["RMSE"] < best_rmse:
                best_rmse = metrics_hw["RMSE"]
                best_test_preds = preds_hw
                best_result = {
                    "Best_Model": "Holt-Winters Seasonal",
                    "Best_Alpha": alpha_hw,
                    "Forecast_Sales": round(fc_hw, 2),
                    **metrics_hw,
                }
        except Exception:
            pass

    if best_result is None:
        raise RuntimeError("Seluruh kandidat model peramalan gagal dilatih.")

    best_result["SES_RMSE"] = round(ses_best_rmse, 2)
    best_result["Holt_Linear_RMSE"] = holt_rmse
    best_result["Holt_Winters_RMSE"] = hw_rmse
    if return_test_preds:
        best_result["_test_preds"] = best_test_preds
    return best_result


def plot_forecast_comparison(
    monthly_sales: pd.DataFrame,
    forecast_df: pd.DataFrame,
    test_preds_map: dict[str, np.ndarray],
    output_path: Path | None = None,
) -> Path:
    """
    Membuat grafik perbandingan penjualan aktual vs. hasil peramalan out-of-sample (12 bulan)
    serta proyeksi bulan ke-49 (2018-01) pada 4 sub-kategori representatif (300 DPI).
    """
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    save_path = output_path or (FIGURES_DIR / "01b_forecast_actual_vs_predicted.png")

    # Pilih 4 sub-kategori representatif yang mencakup variasi model & volume tertinggi
    selected: list[str] = []
    for prefix in ["Holt-Winters", "SES", "Holt Linear"]:
        subset = forecast_df[forecast_df["Best_Model"].str.startswith(prefix)].sort_values(
            "Forecast_Sales", ascending=False
        )
        if not subset.empty:
            selected.append(str(subset.iloc[0]["Sub-Category"]))

    for sub_cat in forecast_df.sort_values("Forecast_Sales", ascending=False)["Sub-Category"]:
        if len(selected) >= 4:
            break
        if sub_cat not in selected:
            selected.append(str(sub_cat))

    months = list(monthly_sales.columns)
    n_months = len(months)
    horizon = len(next(iter(test_preds_map.values())))
    split_idx = n_months - horizon

    fig, axes = plt.subplots(2, 2, figsize=(13, 8), sharex=False)
    axes_flat = axes.flatten()
    x_all = np.arange(n_months)
    x_test = np.arange(split_idx, n_months)
    tick_idx = list(range(0, n_months, 6)) + [n_months - 1]
    tick_labels = [months[i] for i in tick_idx]

    for ax, sub_cat in zip(axes_flat, selected):
        row = forecast_df[forecast_df["Sub-Category"] == sub_cat].iloc[0]
        y_actual = monthly_sales.loc[sub_cat].values.astype(float)
        y_test_pred = test_preds_map[sub_cat]

        ax.plot(x_all[:split_idx + 1], y_actual[:split_idx + 1], color="#4C72B0", linewidth=1.6, label="Data Latih (2014–2016)")
        ax.plot(x_test, y_actual[split_idx:], color="#1B365D", linewidth=2.0, marker="o", markersize=4, label="Aktual Uji (2017)")
        ax.plot(x_test, y_test_pred, color="#DD8452", linewidth=2.0, linestyle="--", marker="s", markersize=4, label="Ramalan Uji (2017)")
        ax.scatter([n_months], [row["Forecast_Sales"]], color="#C44E52", marker="*", s=130, zorder=5, label="Proyeksi 2018-01")
        ax.axvline(split_idx - 0.5, color="gray", linestyle=":", linewidth=1.1)

        ax.set_title(
            f"{sub_cat} | {row['Best_Model']}\n"
            f"RMSE=USD {row['RMSE']:,.2f}, sMAPE={row['sMAPE']:.1f}%, Forecast=USD {row['Forecast_Sales']:,.2f}",
            fontsize=10,
            fontweight="bold",
        )
        ax.set_ylabel("Penjualan Bulanan (USD)", fontsize=9)
        ax.set_xlabel("Periode (YYYY-MM)", fontsize=9)
        ax.set_xticks(tick_idx)
        ax.set_xticklabels(tick_labels, rotation=30, fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc="upper left", fontsize=7.5, framealpha=0.9)

    fig.suptitle(
        "Evaluasi Peramalan Out-of-Sample (36 Bulan Train / 12 Bulan Test) & Proyeksi Bulan ke-49",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(save_path, dpi=FIGURE_DPI)
    plt.close(fig)
    return save_path


def run_forecasting(
    monthly_sales: pd.DataFrame,
    fixed_alpha: float | None = None,
    save_outputs: bool = True,
) -> pd.DataFrame:
    """
    Menjalankan peramalan Exponential Smoothing untuk seluruh 17 Sub-Category
    dan menyimpan hasil evaluasi serta proyeksi ke data/processed/ dan outputs/tables/.
    """
    records = []
    test_preds_map: dict[str, np.ndarray] = {}

    for sub_cat in monthly_sales.index:
        res = fit_best_exponential_smoothing(
            monthly_sales.loc[sub_cat],
            fixed_alpha=fixed_alpha,
            return_test_preds=True,
        )
        test_preds_map[str(sub_cat)] = res.pop("_test_preds")
        records.append({"Sub-Category": sub_cat, **res})

    ordered_cols = [
        "Sub-Category",
        "Best_Model",
        "Best_Alpha",
        "RMSE",
        "MAE",
        "sMAPE",
        "Forecast_Sales",
        "SES_RMSE",
        "Holt_Linear_RMSE",
        "Holt_Winters_RMSE",
    ]
    forecast_df = pd.DataFrame(records)[ordered_cols]

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        forecast_df.to_csv(TABLES_DIR / "01_forecast_results.csv", index=False)
        forecast_df.to_csv(PROCESSED_DIR / "forecast_results.csv", index=False)

        if fixed_alpha is None:
            plot_forecast_comparison(monthly_sales, forecast_df, test_preds_map)

        model_counts = forecast_df["Best_Model"].apply(
            lambda x: "Holt-Winters Seasonal" if "Holt-Winters" in x else ("Holt Linear" if "Holt Linear" in x else "SES")
        ).value_counts().to_dict()
        print(
            f"[Forecasting] Selesai ({model_counts}): "
            f"Rata-rata RMSE = {forecast_df['RMSE'].mean():.2f}, "
            f"Rata-rata MAE = {forecast_df['MAE'].mean():.2f}, "
            f"Rata-rata sMAPE = {forecast_df['sMAPE'].mean():.2f}%"
        )
    return forecast_df
