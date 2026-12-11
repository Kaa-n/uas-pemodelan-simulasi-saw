import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from src.config import (
    CRITERIA_CONFIG,
    ENTITY_COL,
    FIGURE_DPI,
    FIGURES_DIR,
    PROCESSED_DIR,
    TABLES_DIR,
)


def _normalize_criterion(values: np.ndarray, criterion_type: str) -> np.ndarray:
    """Menormalisasi benefit/cost ke [0, 1], termasuk nilai negatif dan nol."""
    minimum = float(np.min(values))
    maximum = float(np.max(values))
    value_range = maximum - minimum

    if np.isclose(value_range, 0.0):
        return np.ones_like(values, dtype=float)

    if criterion_type == "benefit":
        if minimum < 0.0:
            normalized = (values - minimum) / value_range
        elif maximum > 0.0:
            normalized = values / maximum
        else:
            normalized = np.ones_like(values, dtype=float)
    elif criterion_type == "cost":
        if minimum <= 0.0:
            normalized = (maximum - values) / value_range
        else:
            normalized = minimum / values
    else:
        raise ValueError(f"Tipe kriteria tidak valid: {criterion_type}")

    return np.clip(normalized, 0.0, 1.0)


def run_saw(
    decision_matrix: pd.DataFrame,
    weights: dict[str, float],
    criteria_types: dict[str, str],
    entity_col: str = ENTITY_COL,
) -> pd.DataFrame:
    """Menghitung normalisasi SAW dan skor V_i = sum_j(W_j * R_ij)."""
    criteria = list(criteria_types)
    missing_columns = [column for column in [entity_col, *criteria] if column not in decision_matrix]
    if missing_columns:
        raise ValueError(f"Kolom matriks keputusan tidak ditemukan: {missing_columns}")
    if set(weights) != set(criteria):
        raise ValueError("Kunci bobot harus sama dengan kunci tipe kriteria.")

    weight_values = np.asarray([weights[criterion] for criterion in criteria], dtype=float)
    if not np.isfinite(weight_values).all() or (weight_values < 0.0).any():
        raise ValueError("Bobot harus berupa angka finite dan tidak negatif.")
    total_weight = float(weight_values.sum())
    if not np.isclose(total_weight, 1.0, atol=1e-6):
        raise ValueError(f"Total bobot SAW harus 1.0, ditemukan: {total_weight}")

    result = decision_matrix.copy()
    score = np.zeros(len(result), dtype=float)
    for criterion in criteria:
        values = result[criterion].to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError(f"Kriteria '{criterion}' mengandung nilai bukan finite.")
        normalized_values = _normalize_criterion(values, criteria_types[criterion])
        result[f"R_{criterion}"] = normalized_values
        score += float(weights[criterion]) * normalized_values

    result["SAW_Score"] = score
    result = result.sort_values("SAW_Score", ascending=False).reset_index(drop=True)
    result["Rank"] = np.arange(1, len(result) + 1)
    return result


def compute_saw_ranking(
    decision_df: pd.DataFrame, weights_df: pd.DataFrame, save_outputs: bool = True
) -> pd.DataFrame:
    """Menghitung dan, bila diminta, menyimpan peringkat SAW baseline."""
    weight_map = dict(zip(weights_df["Criterion"], weights_df["Weight"].astype(float)))
    criteria_types = {criterion: meta["type"] for criterion, meta in CRITERIA_CONFIG.items()}
    result_df = run_saw(decision_df, weight_map, criteria_types, entity_col=ENTITY_COL)

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        result_df.to_csv(TABLES_DIR / "03_saw_ranking_baseline.csv", index=False)
        result_df.to_csv(PROCESSED_DIR / "saw_ranking_baseline.csv", index=False)
        top3 = result_df.head(3)[[ENTITY_COL, "SAW_Score", "Rank"]].to_dict("records")
        print(f"[SAW] Pemeringkatan selesai. Top 3 Prioritas: {top3}")

    return result_df


def compare_correlation_vs_equal_weights(
    decision_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame | None = None,
    save_outputs: bool = True,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Membandingkan peringkat berbobot korelasi dengan bobot sama rata."""
    criteria_types = {criterion: meta["type"] for criterion, meta in CRITERIA_CONFIG.items()}
    equal_weights = {criterion: 1.0 / len(criteria_types) for criterion in criteria_types}
    correlation_saw = (
        baseline_saw
        if baseline_saw is not None
        else compute_saw_ranking(decision_df, weights_df, save_outputs=False)
    )
    equal_saw = run_saw(decision_df, equal_weights, criteria_types, entity_col=ENTITY_COL)

    comparison = correlation_saw[[ENTITY_COL, "SAW_Score", "Rank"]].rename(
        columns={"SAW_Score": "Correlation_Score", "Rank": "Correlation_Rank"}
    ).merge(
        equal_saw[[ENTITY_COL, "SAW_Score", "Rank"]].rename(
            columns={"SAW_Score": "Equal_Weight_Score", "Rank": "Equal_Weight_Rank"}
        ),
        on=ENTITY_COL,
    )
    comparison["Rank_Shift"] = comparison["Correlation_Rank"] - comparison["Equal_Weight_Rank"]

    rho, p_value = spearmanr(comparison["Correlation_Rank"], comparison["Equal_Weight_Rank"])
    top_n = min(5, len(comparison))
    correlation_top = set(comparison.nsmallest(top_n, "Correlation_Rank")[ENTITY_COL])
    equal_top = set(comparison.nsmallest(top_n, "Equal_Weight_Rank")[ENTITY_COL])
    stats = {
        "spearman_rho": float(rho),
        "p_value": float(p_value),
        "top5_overlap": len(correlation_top & equal_top),
    }

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        FIGURES_DIR.mkdir(parents=True, exist_ok=True)
        comparison.to_csv(TABLES_DIR / "03b_saw_correlation_vs_equal_weights.csv", index=False)
        fig, ax = plt.subplots(figsize=(10, 5.5))
        ordered = comparison.sort_values("Correlation_Rank")
        x = np.arange(len(ordered))
        ax.plot(x, ordered["Correlation_Rank"], marker="o", label="Bobot Korelasi")
        ax.plot(x, ordered["Equal_Weight_Rank"], marker="s", label="Bobot Sama Rata")
        ax.set_xticks(x)
        ax.set_xticklabels(ordered[ENTITY_COL], rotation=35, ha="right")
        ax.set_xlabel("Sub-Category")
        ax.set_ylabel("Peringkat SAW (1 = Terbaik)")
        ax.set_title("Perbandingan Peringkat SAW: Bobot Korelasi vs Bobot Sama Rata")
        ax.legend()
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        fig.tight_layout()
        fig.savefig(FIGURES_DIR / "03b_saw_correlation_vs_equal.png", dpi=FIGURE_DPI)
        plt.close(fig)

    return comparison, stats
