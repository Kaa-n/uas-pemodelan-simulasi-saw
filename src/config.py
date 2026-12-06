from pathlib import Path

# Base Paths
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = ROOT_DIR / "data" / "raw" / "Dataset- Superstore (2015-2018).csv"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
TABLES_DIR = ROOT_DIR / "outputs" / "tables"
FIGURES_DIR = ROOT_DIR / "outputs" / "figures"

# Dataset Parameters
CSV_ENCODING = "latin1"
DATE_COL = "Order Date"
DATE_FORMAT = "%Y/%m/%d"
ENTITY_COL = "Sub-Category"

# Forecasting Parameters (Tahap 1 - Anggota 2)
TEST_HORIZON_MONTHS = 6          # 42 bulan train, 6 bulan test untuk validasi out-of-sample
FORECAST_STEPS = 1               # Proyeksi 1 bulan ke depan (Januari 2018)
SES_ALPHA_GRID = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
HOLT_BETA_DEFAULT = 0.2

# SAW Criteria Definition (Tahap 3 - Anggota 4)
# Tipe kriteria: "benefit" (semakin besar semakin baik) atau "cost" (semakin kecil semakin baik)
CRITERIA_CONFIG = {
    "Forecast_Sales": {"type": "benefit", "label": "Proyeksi Penjualan (C1)"},
    "Mean_Profit": {"type": "benefit", "label": "Rata-rata Profit (C2)"},
    "Total_Quantity": {"type": "benefit", "label": "Total Kuantitas (C3)"},
    "Mean_Discount": {"type": "cost", "label": "Rata-rata Diskon (C4)"},
}
CORRELATION_TARGET = "Total_Profit"

# Simulation Parameters (Tahap 4 - Anggota 5)
SIMULATION_ALPHA_VALUES = [0.2, 0.5, 0.8]
WEIGHT_SHIFT_DELTA = 0.15        # Skenario pergeseran bobot +/- 15%

FIGURE_DPI = 300
SEASONAL_PERIODS = 12
SES_INIT_WINDOW = 3
SMAPE_EPSILON = 1e-9
