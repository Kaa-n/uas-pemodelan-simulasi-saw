import pandas as pd
import numpy as np
from src.config import (
    RAW_DATA_PATH,
    PROCESSED_DIR,
    CSV_ENCODING,
    DATE_COL,
    DATE_FORMAT,
    ENTITY_COL,
)


def load_and_clean_data(filepath=RAW_DATA_PATH) -> pd.DataFrame:
    """Membaca dataset mentah Superstore, memvalidasi kolom, dan membersihkan format tanggal."""
    if not filepath.exists():
        raise FileNotFoundError(
            f"File dataset tidak ditemukan di: {filepath}\n"
            "Pastikan 'Dataset- Superstore (2015-2018).csv' sudah disalin ke folder data/raw/."
        )

    df = pd.read_csv(filepath, encoding=CSV_ENCODING)
    df[DATE_COL] = pd.to_datetime(df[DATE_COL], format=DATE_FORMAT)
    df["YearMonth"] = df[DATE_COL].dt.to_period("M")

    # Hapus duplikat persis jika ada
    df = df.drop_duplicates().reset_index(drop=True)
    return df


def build_monthly_sales_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Mengagregasi Sales bulanan per Sub-Category (17 entitas x 48 bulan penuh)."""
    all_months = pd.period_range(df["YearMonth"].min(), df["YearMonth"].max(), freq="M")
    monthly = (
        df.groupby([ENTITY_COL, "YearMonth"])["Sales"]
        .sum()
        .unstack(fill_value=0.0)
        .reindex(columns=all_months, fill_value=0.0)
    )
    monthly.columns = monthly.columns.astype(str)
    return monthly


def build_entity_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Menyusun tabel ringkasan atribut per Sub-Category untuk tahap Korelasi dan SAW."""
    summary = (
        df.groupby(ENTITY_COL)
        .agg(
            Total_Sales=("Sales", "sum"),
            Mean_Sales=("Sales", "mean"),
            Total_Profit=("Profit", "sum"),
            Mean_Profit=("Profit", "mean"),
            Total_Quantity=("Quantity", "sum"),
            Mean_Discount=("Discount", "mean"),
            Transaction_Count=("Order ID", "count"),
        )
        .reset_index()
    )
    return summary


def run_preprocessing() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Menjalankan seluruh pipeline Tahap 1 (Preprocessing) dan menyimpan hasil ke data/processed/."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df = load_and_clean_data()
    monthly_sales = build_monthly_sales_matrix(df)
    entity_summary = build_entity_summary(df)

    monthly_sales.to_csv(PROCESSED_DIR / "monthly_sales_matrix.csv")
    entity_summary.to_csv(PROCESSED_DIR / "entity_summary.csv", index=False)
    print(f"[Preprocessing] Selesai: {len(entity_summary)} Sub-Category x {monthly_sales.shape[1]} bulan.")
    return monthly_sales, entity_summary
