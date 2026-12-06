import numpy as np
import pandas as pd
from src.config import CRITERIA_CONFIG, ENTITY_COL, TABLES_DIR


def compute_saw_ranking(
    decision_df: pd.DataFrame, weights_df: pd.DataFrame, save_outputs: bool = True
) -> pd.DataFrame:
    """
    Menghitung matriks normalisasi SAW (Benefit & Cost) dan skor preferensi akhir (V_i),
    lalu mengurutkan peringkat prioritas ke-17 Sub-Category.
    """
    df = decision_df.copy()
    norm_df = pd.DataFrame({ENTITY_COL: df[ENTITY_COL]})

    weight_map = dict(zip(weights_df["Criterion"], weights_df["Weight"]))
    total_w = sum(weight_map.values())
    if not np.isclose(total_w, 1.0, atol=1e-3):
        raise ValueError(f"Total bobot SAW harus 1.0, ditemukan: {total_w}")

    for crit, meta in CRITERIA_CONFIG.items():
        col_vals = df[crit].values.astype(float)
        if meta["type"] == "benefit":
            max_val = np.max(col_vals)
            if max_val == 0:
                raise ValueError(f"Nilai maksimum kriteria benefit '{crit}' adalah 0.")
            norm_df[f"R_{crit}"] = col_vals / max_val
        elif meta["type"] == "cost":
            min_val = np.min(col_vals)
            if np.any(col_vals <= 0):
                raise ValueError(f"Kriteria cost '{crit}' mengandung nilai <= 0.")
            norm_df[f"R_{crit}"] = min_val / col_vals
        else:
            raise ValueError(f"Tipe kriteria tidak valid: {meta['type']}")

    # Hitung skor preferensi V_i = sum(w_j * r_ij)
    v_scores = np.zeros(len(df), dtype=float)
    for crit in CRITERIA_CONFIG:
        v_scores += weight_map[crit] * norm_df[f"R_{crit}"].values

    result_df = pd.concat([df[[ENTITY_COL] + list(CRITERIA_CONFIG.keys())], norm_df.drop(columns=[ENTITY_COL])], axis=1)
    result_df["SAW_Score"] = np.round(v_scores, 4)
    result_df = result_df.sort_values(by="SAW_Score", ascending=False).reset_index(drop=True)
    result_df["Rank"] = result_df.index + 1

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        result_df.to_csv(TABLES_DIR / "03_saw_ranking_baseline.csv", index=False)
        top3 = result_df.head(3)[[ENTITY_COL, "SAW_Score", "Rank"]].to_dict("records")
        print(f"[SAW] Pemeringkatan selesai. Top 3 Prioritas: {top3}")

    return result_df
