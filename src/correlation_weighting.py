import numpy as np
import pandas as pd
from scipy.stats import pearsonr
from src.config import CRITERIA_CONFIG, CORRELATION_TARGET, TABLES_DIR


def compute_correlation_weights(decision_df: pd.DataFrame, save_outputs: bool = True) -> pd.DataFrame:
    """
    Menghitung korelasi Pearson (r dan p-value) antara setiap kriteria SAW terhadap
    variabel target (Total_Profit), lalu menormalisasi |r| menjadi bobot objektif (jumlah = 1.0).
    """
    rows = []
    target_values = decision_df[CORRELATION_TARGET].values.astype(float)

    for crit, meta in CRITERIA_CONFIG.items():
        crit_values = decision_df[crit].values.astype(float)
        r_val, p_val = pearsonr(crit_values, target_values)
        rows.append(
            {
                "Criterion": crit,
                "Label": meta["label"],
                "Type": meta["type"],
                "Pearson_r": round(float(r_val), 4),
                "Abs_r": round(float(abs(r_val)), 4),
                "p_value": round(float(p_val), 4),
            }
        )

    weights_df = pd.DataFrame(rows)
    total_abs_r = weights_df["Abs_r"].sum()
    if total_abs_r == 0:
        weights_df["Weight"] = round(1.0 / len(weights_df), 4)
    else:
        weights_df["Weight"] = weights_df["Abs_r"] / total_abs_r

    # Pastikan jumlah bobot tepat 1.0
    weights_df["Weight"] = weights_df["Weight"].round(4)
    diff = round(1.0 - weights_df["Weight"].sum(), 4)
    weights_df.loc[weights_df["Weight"].idxmax(), "Weight"] += diff
    weights_df["Weight"] = weights_df["Weight"].round(4)

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        weights_df.to_csv(TABLES_DIR / "02_correlation_weights.csv", index=False)
        print("[Correlation] Bobot objektif berhasil dihitung:")
        for _, row in weights_df.iterrows():
            print(f"   - {row['Label']}: r = {row['Pearson_r']:+.4f} -> Bobot W = {row['Weight']:.4f}")

    return weights_df
