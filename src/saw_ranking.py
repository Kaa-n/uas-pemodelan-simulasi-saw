import logging

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

from src.config import (
    CRITERIA_CONFIG, ENTITY_COL, FIGURE_DPI, FIGURES_DIR,
    MINMAX_EPSILON, PROCESSED_DIR, TABLES_DIR,
)


def run_saw(
    decision_matrix: pd.DataFrame,
    weights: dict[str, float],
    criteria_types: dict[str, str],
    entity_col: str = ENTITY_COL,
) -> pd.DataFrame:
    """Normalize benefit/cost criteria and rank by V_i = sum(w_j * R_ij).

    Negative benefits are shifted by -min(x) + epsilon. Zero costs use
    reversed min-max scaling. Constant criteria receive equal utility.
    """
    criteria = list(criteria_types)
    if not criteria or decision_matrix.empty or set(weights) != set(criteria):
        raise ValueError("Matriks dan kriteria/bobot SAW tidak sesuai.")
    weight_values = np.array([weights[c] for c in criteria], dtype=float)
    if (not np.isfinite(weight_values).all() or (weight_values < 0).any()
            or not np.isclose(weight_values.sum(), 1.0, atol=1e-6, rtol=0)):
        raise ValueError("Bobot SAW harus finite, non-negatif, dan berjumlah 1.")
    result = decision_matrix[[entity_col] + criteria].copy().reset_index(drop=True)
    scores = np.zeros(len(result))
    for criterion, kind in criteria_types.items():
        values = result[criterion].to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError(f"Kriteria {criterion} mengandung NaN/inf.")
        if kind == "benefit":
            if values.min() < 0:
                logging.getLogger(__name__).info(
                    "SAW %s: pergeseran linier -min(x) + epsilon", criterion
                )
                values = values - values.min() + MINMAX_EPSILON
            normalized = values / values.max() if values.max() > 0 else np.ones(len(values))
        elif kind == "cost":
            if values.min() < 0:
                raise ValueError(f"Kriteria cost {criterion} tidak boleh negatif.")
            if values.min() == 0:
                span = values.max() - values.min()
                normalized = (values.max() - values) / span if span > 0 else np.ones(len(values))
            else:
                normalized = values.min() / values
        else:
            raise ValueError(f"Tipe kriteria tidak valid: {kind}")
        result[f"R_{criterion}"] = normalized
        scores += weights[criterion] * normalized
    result["SAW_Score"] = scores
    result = result.sort_values("SAW_Score", ascending=False, kind="stable").reset_index(drop=True)
    result["SAW_Score"] = result["SAW_Score"].round(4)
    result["Rank"] = np.arange(1, len(result) + 1)
    return result


def compute_saw_ranking(
    decision_df: pd.DataFrame, weights_df: pd.DataFrame, save_outputs: bool = True
) -> pd.DataFrame:
    """Compute the baseline SAW ranking and export its normalized matrix."""
    result = run_saw(
        decision_df, dict(zip(weights_df["Criterion"], weights_df["Weight"])),
        {criterion: meta["type"] for criterion, meta in CRITERIA_CONFIG.items()},
    )
    if save_outputs:
        for directory, filename in [
            (PROCESSED_DIR, "saw_ranking_baseline.csv"),
            (TABLES_DIR, "03_saw_ranking_baseline.csv"),
        ]:
            directory.mkdir(parents=True, exist_ok=True)
            result.to_csv(directory / filename, index=False)
        if (decision_df["Profit_Margin"] < 0).any():
            print("[SAW] Margin negatif dinormalisasi dengan pergeseran -min(x) + epsilon.")
        print(f"[SAW] Top 3 Prioritas: {result.head(3)[ENTITY_COL].tolist()}")
    return result


def compare_correlation_vs_equal_weights(
    decision_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame | None = None,
    save_outputs: bool = True,
) -> tuple[pd.DataFrame, dict[str, float | int]]:
    """Compare objective and equal weights using rank correlations and overlap."""
    baseline = baseline_saw if baseline_saw is not None else compute_saw_ranking(
        decision_df, weights_df, save_outputs=False
    )
    equal = run_saw(
        decision_df, {c: 1.0 / len(CRITERIA_CONFIG) for c in CRITERIA_CONFIG},
        {c: meta["type"] for c, meta in CRITERIA_CONFIG.items()},
    )
    comparison = baseline[[ENTITY_COL, "SAW_Score", "Rank"]].rename(
        columns={"SAW_Score": "Corr_SAW_Score", "Rank": "Corr_Rank"}
    ).merge(equal[[ENTITY_COL, "SAW_Score", "Rank"]].rename(
        columns={"SAW_Score": "Equal_SAW_Score", "Rank": "Equal_Rank"}
    ), on=ENTITY_COL, validate="one_to_one")
    comparison["Score_Diff"] = (comparison["Corr_SAW_Score"] - comparison["Equal_SAW_Score"]).round(4)
    comparison["Rank_Shift"] = comparison["Corr_Rank"] - comparison["Equal_Rank"]
    comparison["Abs_Rank_Shift"] = comparison["Rank_Shift"].abs()
    rho, _ = spearmanr(comparison["Corr_Rank"], comparison["Equal_Rank"])
    tau, _ = kendalltau(comparison["Corr_Rank"], comparison["Equal_Rank"])
    stats = {
        "spearman_rho": float(rho), "kendall_tau": float(tau),
        "top5_overlap": len(set(baseline.head(5)[ENTITY_COL]) & set(equal.head(5)[ENTITY_COL])),
    }
    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        FIGURES_DIR.mkdir(parents=True, exist_ok=True)
        comparison.to_csv(TABLES_DIR / "03b_saw_correlation_vs_equal_weights.csv", index=False)
        fig, ax = plt.subplots(figsize=(11, 6))
        x = np.arange(len(comparison))
        ax.bar(x - 0.2, comparison["Corr_SAW_Score"], 0.4, label="Bobot korelasi", color="#0072B2")
        ax.bar(x + 0.2, comparison["Equal_SAW_Score"], 0.4, label="Bobot rata", color="#E69F00")
        ax.set_xticks(x, comparison[ENTITY_COL], rotation=45, ha="right")
        ax.set_xlabel("Sub-Category Produk")
        ax.set_ylabel("Skor Preferensi SAW (V_i)")
        ax.set_title(f"Perbandingan Bobot Korelasi dan Bobot Rata (Spearman rho = {rho:.4f})")
        ax.legend()
        fig.tight_layout()
        fig.savefig(FIGURES_DIR / "03b_saw_correlation_vs_equal.png", dpi=FIGURE_DPI)
        plt.close(fig)
    return comparison, stats
