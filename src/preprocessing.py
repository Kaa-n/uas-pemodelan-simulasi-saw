from pathlib import Path
import numpy as np
import pandas as pd

from src.config import (
    CSV_ENCODING,
    CSV_FALLBACK_ENCODING,
    DATE_COL,
    DATE_FORMAT,
    END_MONTH,
    ENTITY_COL,
    EXPECTED_MONTHS,
    EXPECTED_SUBCATEGORIES,
    NUMERIC_AUDIT_COLUMNS,
    PROCESSED_DIR,
    RAW_DATA_PATH,
    REQUIRED_COLUMNS,
    START_MONTH,
    TABLES_DIR,
)


def load_and_clean_data(filepath: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """
    Membaca dataset mentah Superstore secara read-only dengan fallback encoding,
    memvalidasi keberadaan kolom wajib, mengonversi Order Date, dan menghapus duplikat persis.
    """
    if not filepath.exists():
        raise FileNotFoundError(
            f"File dataset tidak ditemukan di: {filepath}\n"
            "Pastikan 'Dataset- Superstore (2015-2018).csv' sudah tersedia di folder data/raw/."
        )

    try:
        df = pd.read_csv(filepath, encoding=CSV_ENCODING)
    except UnicodeDecodeError:
        df = pd.read_csv(filepath, encoding=CSV_FALLBACK_ENCODING)

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Kolom wajib tidak ditemukan pada dataset: {missing_cols}")

    df[DATE_COL] = pd.to_datetime(df[DATE_COL], format=DATE_FORMAT)
    df["YearMonth"] = df[DATE_COL].dt.to_period("M")

    # Hapus duplikat persis jika ada tanpa memodifikasi file mentah
    df = df.drop_duplicates().reset_index(drop=True)
    return df


def compute_descriptive_statistics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Menghitung statistik deskriptif lengkap untuk variabel numerik utama
    (Sales, Quantity, Discount, Profit).
    """
    rows = []
    for col in NUMERIC_AUDIT_COLUMNS:
        series = df[col].astype(float)
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        rows.append(
            {
                "Variable": col,
                "Count": int(series.count()),
                "Missing": int(series.isna().sum()),
                "Mean": round(float(series.mean()), 2),
                "Std_Dev": round(float(series.std(ddof=1)), 2),
                "Min": round(float(series.min()), 2),
                "Q1_25%": round(q1, 2),
                "Median_50%": round(float(series.median()), 2),
                "Q3_75%": round(q3, 2),
                "Max": round(float(series.max()), 2),
                "IQR": round(q3 - q1, 2),
                "Skewness": round(float(series.skew()), 2),
            }
        )
    return pd.DataFrame(rows)


def detect_transaction_outliers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Mendeteksi outlier transaksi menggunakan metode Interquartile Range (IQR = Q3 - Q1)
    dengan batas [Q1 - 1.5*IQR, Q3 + 1.5*IQR] untuk audit kualitas data ritel.
    Catatan: Outlier transaksi bisnis nyata tetap dipertahankan dalam agregasi.
    """
    rows = []
    total_rows = len(df)
    for col in NUMERIC_AUDIT_COLUMNS:
        series = df[col].astype(float)
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        outlier_mask = (series < lower_bound) | (series > upper_bound)
        n_outliers = int(outlier_mask.sum())
        n_low = int((series < lower_bound).sum())
        n_high = int((series > upper_bound).sum())

        rows.append(
            {
                "Variable": col,
                "Q1": round(q1, 2),
                "Q3": round(q3, 2),
                "IQR": round(iqr, 2),
                "Lower_Bound": round(lower_bound, 2),
                "Upper_Bound": round(upper_bound, 2),
                "Outlier_Low_Count": n_low,
                "Outlier_High_Count": n_high,
                "Total_Outliers": n_outliers,
                "Outlier_Pct": round((n_outliers / total_rows) * 100.0, 2) if total_rows > 0 else 0.0,
            }
        )
    return pd.DataFrame(rows)


def build_monthly_sales_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """
    Mengagregasi total Sales per bulan (YYYY-MM) untuk seluruh Sub-Category
    dan melakukan reindexing kalender penuh 48 bulan (2014-01 s.d. 2017-12)
    dengan pengisian 0.0 untuk bulan tanpa transaksi.
    """
    all_months = pd.period_range(START_MONTH, END_MONTH, freq="M")
    monthly = (
        df.groupby([ENTITY_COL, "YearMonth"])["Sales"]
        .sum()
        .unstack(fill_value=0.0)
        .reindex(columns=all_months, fill_value=0.0)
        .sort_index()
    )
    monthly.columns = monthly.columns.astype(str)
    return monthly


def build_entity_summary(
    df: pd.DataFrame, monthly_sales: pd.DataFrame | None = None
) -> pd.DataFrame:
    """
    Menyusun tabel fitur agregat per Sub-Category:
    Total_Sales, Total_Profit, Profit_Margin, Total_Quantity, Avg_Discount,
    serta metadata Transaction_Count dan Zero_Sales_Months.
    """
    agg_dict: dict[str, tuple[str, str]] = {
        "Total_Sales": ("Sales", "sum"),
        "Mean_Sales": ("Sales", "mean"),
        "Total_Profit": ("Profit", "sum"),
        "Mean_Profit": ("Profit", "mean"),
        "Total_Quantity": ("Quantity", "sum"),
        "Avg_Discount": ("Discount", "mean"),
    }
    if "Order ID" in df.columns:
        agg_dict["Transaction_Count"] = ("Order ID", "count")
    else:
        agg_dict["Transaction_Count"] = ("Sales", "count")

    summary = df.groupby(ENTITY_COL).agg(**agg_dict).reset_index().sort_values(ENTITY_COL)
    summary["Profit_Margin"] = np.where(
        summary["Total_Sales"] != 0,
        summary["Total_Profit"] / summary["Total_Sales"],
        0.0,
    )

    if monthly_sales is not None:
        zero_counts = (monthly_sales == 0.0).sum(axis=1).rename("Zero_Sales_Months")
        summary = summary.merge(zero_counts, on=ENTITY_COL, how="left")
    else:
        summary["Zero_Sales_Months"] = 0

    return summary.reset_index(drop=True)


def validate_completeness(
    monthly_sales: pd.DataFrame,
    entity_summary: pd.DataFrame,
    expected_subcategories: int = EXPECTED_SUBCATEGORIES,
    expected_months: int = EXPECTED_MONTHS,
) -> dict[str, object]:
    """
    Memvalidasi kelengkapan matriks deret waktu (17 Sub-Category x 48 bulan berurutan)
    dan integritas tabel fitur ringkasan.
    """
    n_subcats, n_months = monthly_sales.shape
    expected_month_cols = [str(p) for p in pd.period_range(START_MONTH, END_MONTH, freq="M")]

    if n_subcats != expected_subcategories:
        raise ValueError(
            f"Jumlah Sub-Category tidak sesuai: {n_subcats} (diharapkan {expected_subcategories})."
        )
    if n_months != expected_months:
        raise ValueError(
            f"Jumlah bulan tidak sesuai: {n_months} (diharapkan {expected_months})."
        )
    if list(monthly_sales.columns) != expected_month_cols:
        raise ValueError("Urutan kolom bulan tidak kontinyu dari 2014-01 hingga 2017-12.")
    if monthly_sales.isna().any().any():
        raise ValueError("Matriks penjualan bulanan mengandung nilai NaN.")
    if len(entity_summary) != expected_subcategories:
        raise ValueError(
            f"Jumlah baris ringkasan tidak sesuai: {len(entity_summary)} (diharapkan {expected_subcategories})."
        )
    if entity_summary[ENTITY_COL].nunique() != expected_subcategories:
        raise ValueError("Terdapat duplikasi atau kekurangan kunci Sub-Category.")

    zero_month_subcats = int((monthly_sales == 0.0).any(axis=1).sum())
    return {
        "n_subcategories": n_subcats,
        "n_months": n_months,
        "start_month": monthly_sales.columns[0],
        "end_month": monthly_sales.columns[-1],
        "subcategories_with_zero_months": zero_month_subcats,
        "total_zero_cells": int((monthly_sales == 0.0).sum().sum()),
        "is_valid": True,
    }


def run_preprocessing() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Menjalankan seluruh pipeline Tahap 0 (Preprocessing & Audit Data)
    serta menyimpan hasil ke data/processed/ dan outputs/tables/.
    """
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    df = load_and_clean_data()
    desc_stats = compute_descriptive_statistics(df)
    outliers_df = detect_transaction_outliers(df)
    monthly_sales = build_monthly_sales_matrix(df)
    entity_summary = build_entity_summary(df, monthly_sales=monthly_sales)
    validation = validate_completeness(monthly_sales, entity_summary)

    # Simpan kontrak output ke data/processed/
    monthly_sales.to_csv(PROCESSED_DIR / "monthly_sales_by_subcategory.csv")
    entity_summary.to_csv(PROCESSED_DIR / "subcategory_summary_features.csv", index=False)

    # Simpan tabel audit siap cetak ke outputs/tables/
    desc_stats.to_csv(TABLES_DIR / "00_descriptive_statistics.csv", index=False)
    outliers_df.to_csv(TABLES_DIR / "00_outlier_detection.csv", index=False)
    summary_export = entity_summary.copy()
    for col in ["Total_Sales", "Mean_Sales", "Total_Profit", "Mean_Profit"]:
        summary_export[col] = summary_export[col].round(2)
    summary_export["Profit_Margin"] = (summary_export["Profit_Margin"] * 100.0).round(2)
    summary_export["Avg_Discount"] = (summary_export["Avg_Discount"] * 100.0).round(2)
    summary_export = summary_export.rename(
        columns={"Profit_Margin": "Profit_Margin_Pct", "Avg_Discount": "Avg_Discount_Pct"}
    )
    summary_export.to_csv(TABLES_DIR / "00_subcategory_summary.csv", index=False)

    print(
        f"[Preprocessing] Selesai: {len(df)} transaksi valid | "
        f"{validation['n_subcategories']} Sub-Category x {validation['n_months']} bulan "
        f"({validation['start_month']} s.d. {validation['end_month']}) | "
        f"{validation['subcategories_with_zero_months']} Sub-Category memiliki bulan penjualan 0."
    )
    return monthly_sales, entity_summary
