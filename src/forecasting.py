import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import SimpleExpSmoothing, Holt
from src.config import (
    PROCESSED_DIR,
    TABLES_DIR,
    TEST_HORIZON_MONTHS,
    SES_ALPHA_GRID,
)

warnings.filterwarnings("ignore")


def compute_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict:
    """Menghitung MAE, RMSE, dan sMAPE (aman terhadap nilai aktual 0)."""
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    mae = np.mean(np.abs(actual - predicted))
    rmse = np.sqrt(np.mean((actual - predicted) ** 2))
    denom = np.abs(actual) + np.abs(predicted)
    smape = np.mean(np.where(denom == 0, 0.0, 200.0 * np.abs(actual - predicted) / denom))
    return {"MAE": round(mae, 4), "RMSE": round(rmse, 4), "sMAPE": round(smape, 2)}


def fit_best_exponential_smoothing(series: pd.Series, fixed_alpha: float | None = None) -> dict:
    """
    Memilih model Exponential Smoothing terbaik (SES dengan grid alpha vs Holt Linear)
    berdasarkan RMSE terendah pada data uji (6 bulan terakhir), lalu memproyeksikan 1 bulan ke depan.
    """
    y = series.values.astype(float)
    train, test = y[:-TEST_HORIZON_MONTHS], y[-TEST_HORIZON_MONTHS:]

    if fixed_alpha is not None:
        model_test = SimpleExpSmoothing(train, initialization_method="estimated").fit(
            smoothing_level=fixed_alpha, optimized=False
        )
        preds_test = np.maximum(0.0, model_test.forecast(TEST_HORIZON_MONTHS))
        metrics = compute_metrics(test, preds_test)

        full_model = SimpleExpSmoothing(y, initialization_method="estimated").fit(
            smoothing_level=fixed_alpha, optimized=False
        )
        next_forecast = float(max(0.0, full_model.forecast(1)[0]))
        return {
            "Best_Model": f"SES (alpha={fixed_alpha})",
            "Alpha": fixed_alpha,
            "Forecast_Sales": round(next_forecast, 4),
            **metrics,
        }

    best_result = None
    best_rmse = float("inf")

    # Evaluasi kandidat Single Exponential Smoothing (SES)
    for alpha in SES_ALPHA_GRID:
        try:
            m = SimpleExpSmoothing(train, initialization_method="estimated").fit(
                smoothing_level=alpha, optimized=False
            )
            preds = np.maximum(0.0, m.forecast(TEST_HORIZON_MONTHS))
            metrics = compute_metrics(test, preds)
            if metrics["RMSE"] < best_rmse:
                best_rmse = metrics["RMSE"]
                full_m = SimpleExpSmoothing(y, initialization_method="estimated").fit(
                    smoothing_level=alpha, optimized=False
                )
                best_result = {
                    "Best_Model": f"SES (alpha={alpha})",
                    "Alpha": alpha,
                    "Forecast_Sales": round(float(max(0.0, full_m.forecast(1)[0])), 4),
                    **metrics,
                }
        except Exception:
            continue

    # Evaluasi kandidat Holt's Linear Trend
    try:
        m_holt = Holt(train, initialization_method="estimated").fit(optimized=True)
        preds_holt = np.maximum(0.0, m_holt.forecast(TEST_HORIZON_MONTHS))
        metrics_holt = compute_metrics(test, preds_holt)
        if metrics_holt["RMSE"] < best_rmse:
            full_holt = Holt(y, initialization_method="estimated").fit(optimized=True)
            alpha_est = round(float(full_holt.params.get("smoothing_level", 0.3)), 4)
            best_result = {
                "Best_Model": "Holt Linear",
                "Alpha": alpha_est,
                "Forecast_Sales": round(float(max(0.0, full_holt.forecast(1)[0])), 4),
                **metrics_holt,
            }
    except Exception:
        pass

    return best_result


def run_forecasting(
    monthly_sales: pd.DataFrame, fixed_alpha: float | None = None, save_outputs: bool = True
) -> pd.DataFrame:
    """Menjalankan peramalan Exponential Smoothing untuk seluruh 17 Sub-Category."""
    records = []
    for sub_cat in monthly_sales.index:
        res = fit_best_exponential_smoothing(monthly_sales.loc[sub_cat], fixed_alpha=fixed_alpha)
        records.append({"Sub-Category": sub_cat, **res})

    forecast_df = pd.DataFrame(records)
    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        forecast_df.to_csv(TABLES_DIR / "01_forecast_results.csv", index=False)
        forecast_df.to_csv(PROCESSED_DIR / "forecast_results.csv", index=False)
        print(
            f"[Forecasting] Selesai: Rata-rata RMSE = {forecast_df['RMSE'].mean():.2f}, "
            f"Rata-rata sMAPE = {forecast_df['sMAPE'].mean():.2f}%"
        )
    return forecast_df
