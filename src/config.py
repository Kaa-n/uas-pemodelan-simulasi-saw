from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = ROOT_DIR / "data" / "raw" / "Dataset- Superstore (2015-2018).csv"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
TABLES_DIR = ROOT_DIR / "outputs" / "tables"
FIGURES_DIR = ROOT_DIR / "outputs" / "figures"
REPORT_DIR = ROOT_DIR / "report"

CSV_ENCODING = "latin1"
CSV_FALLBACK_ENCODING = "utf-8"
DATE_COL = "Order Date"
DATE_FORMAT = "%Y/%m/%d"
ENTITY_COL = "Sub-Category"
REQUIRED_COLUMNS = [
    "Order Date",
    "Sub-Category",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]
NUMERIC_AUDIT_COLUMNS = ["Sales", "Quantity", "Discount", "Profit"]
EXPECTED_SUBCATEGORIES = 17
EXPECTED_MONTHS = 48
START_MONTH = "2014-01"
END_MONTH = "2017-12"

TRAIN_MONTHS = 36
TEST_HORIZON_MONTHS = 12
FORECAST_STEPS = 1
SES_ALPHA_GRID = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
SES_INIT_WINDOW = 3
SEASONAL_PERIODS = 12
SMAPE_EPSILON = 1e-9

CRITERIA_CONFIG = {
    "Forecast_Sales": {"type": "benefit", "label": "Proyeksi Penjualan (C1)"},
    "Profit_Margin": {"type": "benefit", "label": "Margin Profit (C2)"},
    "Total_Quantity": {"type": "benefit", "label": "Total Kuantitas (C3)"},
    "Avg_Discount": {"type": "cost", "label": "Rata-rata Diskon (C4)"},
}
CORRELATION_TARGET = "Total_Sales"
MINMAX_EPSILON = 1e-9

SIMULATION_ALPHA_VALUES = [0.2, 0.5, 0.8]
WEIGHT_SHIFT_DELTA = 0.15
DISCOUNT_REDUCTION_RATE = 0.25
LOSS_SUBCATEGORIES = ["Tables", "Bookcases", "Supplies"]
FIGURE_DPI = 300
