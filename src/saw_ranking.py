from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

from src.config import (
    CRITERIA_CONFIG,
    ENTITY_COL,
    FIGURE_DPI,
    FIGURES_DIR,
    MINMAX_EPSILON,
    PROCESSED_DIR,
    TABLES_DIR,
)


def run_saw(
    decision_matrix: pd.DataFrame,
    weights: dict[str, float],
    criteria_types: dict[str, str],
    entity_col: str = ENTITY_COL,
    verbose_shift_log: bool = False,
) -> pd.DataFrame:
    """
    Fungsi modular inti Simple Additive Weighting (SAW):
      1. Normalisasi Benefit: R_ij = X_ij / max(X_j). Jika min(X_j) < 0, dilakukan
         pergeseran linier X'_ij = X_ij - min(X_j) + eps agar R_ij berada pada [0, 1].
      2. Normalisasi Cost: R_ij = min(X_j) / X_ij. Jika terdapat nilai <= 0, digunakan
         normalisasi Min-Max terbalik (max(X_j) - X_ij) / (max(X_j) - min(X_j)).
      3. Skor Preferensi: V_i = sum_j (W_j * R_ij), diurutkan menurun (Rank 1 = tertinggi).
    """
    df = decision_matrix.copy().reset_index(drop=True)
    total_w = float(sum(weights.values()))
    if abs(total_w - 1.0) >= 1e-3:
        raise ValueError(f"Total bobot SAW harus 1.0, ditemukan: {total_w}")

    norm_cols: dict[str, np.ndarray] = {}
    for crit, ctype in criteria_types.items():
        if crit not in df.columns:
            raise ValueError(f"Kolom kriteria '{crit}' tidak ditemukan pada matriks keputusan.")
        col_vals = df[crit].values.astype(float)

        if ctype == "benefit":
            min_val = float(np.min(col_vals))
            if min_val < 0.0:
                shifted = col_vals - min_val + MINMAX_EPSILON
                max_shifted = float(np.max(shifted))
                if max_shifted <= 0.0:
                    raise ValueError(f"Rentang kriteria benefit '{crit}' tidak valid setelah pergeseran.")
                norm_vals = shifted / max_shifted
                if verbose_shift_log:
                    print(
                        f"   [SAW Edge-Case] Kriteria benefit '{crit}' memiliki min={min_val:.4f} < 0; "
                        f"diterapkan pergeseran linier X' = X - ({min_val:.4f}) + 1e-9."
                    )
            else:
                max_val = float(np.max(col_vals))
                if max_val == 0.0:
                    norm_vals = np.zeros_like(col_vals)
                else:
                    norm_vals = col_vals / max_val
        elif ctype == "cost":
            min_val = float(np.min(col_vals))
            if min_val <= 0.0:
                max_val = float(np.max(col_vals))
                span = max_val - min_val
                if span <= 0.0:
                    norm_vals = np.ones_like(col_vals)
                else:
                    norm_vals = (max_val - col_vals) / span
                if verbose_shift_log:
                    print(
                        f"   [SAW Edge-Case] Kriteria cost '{crit}' memiliki min={min_val:.4f} <= 0; "
                        "diterapkan normalisasi Min-Max terbalik."
                    )
            else:
                norm_vals = min_val / col_vals
        else:
            raise ValueError(f"Tipe kriteria tidak valid untuk '{crit}': {ctype}")

        # Validasi ketat R_ij in [0, 1], tanpa NaN atau inf
        if np.isnan(norm_vals).any() or np.isinf(norm_vals).any():
            raise ValueError(f"Normalisasi '{crit}' menghasilkan NaN atau Inf.")
        if (norm_vals < -1e-12).any() or (norm_vals > 1.0 + 1e-12).any():
            raise ValueError(f"Normalisasi '{crit}' berada di luar rentang [0, 1].")
        norm_cols[f"R_{crit}"] = np.clip(norm_vals, 0.0, 1.0)

    v_scores = np.zeros(len(df), dtype=float)
    for crit in criteria_types:
        v_scores += float(weights[crit]) * norm_cols[f"R_{crit}"]

    crit_list = list(criteria_types.keys())
    norm_df = pd.DataFrame(norm_cols)
    result_df = pd.concat([df[[entity_col] + crit_list], norm_df], axis=1)
    result_df["SAW_Score"] = np.round(v_scores, 4)
    result_df = (
        result_df.sort_values(by=["SAW_Score", entity_col], ascending=[False, True])
        .reset_index(drop=True)
    )
    result_df["Rank"] = result_df.index + 1
    return result_df


def compute_saw_ranking(
    decision_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    save_outputs: bool = True,
) -> pd.DataFrame:
    """
    Wrapper SAW berbasis DataFrame bobot (hasil modul Correlation Weighting)
    serta ekspor peringkat baseline ke data/processed/ dan outputs/tables/.
    """
    weight_map = dict(zip(weights_df["Criterion"], weights_df["Weight"]))
    criteria_types = {crit: meta["type"] for crit, meta in CRITERIA_CONFIG.items()}

    result_df = run_saw(
        decision_matrix=decision_df,
        weights=weight_map,
        criteria_types=criteria_types,
        entity_col=ENTITY_COL,
        verbose_shift_log=save_outputs,
    )

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        export_df = result_df.copy()
        for col in ["Forecast_Sales", "Total_Quantity"]:
            if col in export_df.columns:
                export_df[col] = export_df[col].round(2)
        for col in ["Profit_Margin", "Avg_Discount"] + [f"R_{c}" for c in CRITERIA_CONFIG]:
            if col in export_df.columns:
                export_df[col] = export_df[col].round(4)

        export_df.to_csv(TABLES_DIR / "03_saw_ranking_baseline.csv", index=False)
        export_df.to_csv(PROCESSED_DIR / "saw_ranking_baseline.csv", index=False)
        top3 = result_df.head(3)[[ENTITY_COL, "SAW_Score", "Rank"]].to_dict("records")
        print(f"[SAW] Pemeringkatan selesai. Top 3 Prioritas: {top3}")

    return result_df


def compare_correlation_vs_equal_weights(
    decision_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame | None = None,
    save_outputs: bool = True,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """
    Membandingkan peringkat SAW berbasis bobot objektif Korelasi Pearson
    terhadap bobot rata (Equal Weights: 0.25 per kriteria) sebagai validasi sensitivitas metode.
    """
    if baseline_saw is None:
        baseline_saw = compute_saw_ranking(decision_df, weights_df, save_outputs=False)

    criteria_types = {crit: meta["type"] for crit, meta in CRITERIA_CONFIG.items()}
    n_crit = len(criteria_types)
    equal_weights = {crit: 1.0 / n_crit for crit in criteria_types}

    equal_saw = run_saw(
        decision_matrix=decision_df,
        weights=equal_weights,
        criteria_types=criteria_types,
        entity_col=ENTITY_COL,
        verbose_shift_log=False,
    )

    comp = baseline_saw[[ENTITY_COL, "SAW_Score", "Rank"]].rename(
        columns={"SAW_Score": "Corr_SAW_Score", "Rank": "Corr_Rank"}
    ).merge(
        equal_saw[[ENTITY_COL, "SAW_Score", "Rank"]].rename(
            columns={"SAW_Score": "Equal_SAW_Score", "Rank": "Equal_Rank"}
        ),
        on=ENTITY_COL,
    )
    comp["Score_Diff"] = (comp["Corr_SAW_Score"] - comp["Equal_SAW_Score"]).round(4)
    comp["Rank_Shift"] = comp["Corr_Rank"] - comp["Equal_Rank"]
    comp["Abs_Rank_Shift"] = comp["Rank_Shift"].abs()
    comp = comp.sort_values("Corr_Rank").reset_index(drop=True)

    aligned = comp.sort_values(ENTITY_COL)
    rho, rho_p = spearmanr(aligned["Corr_Rank"], aligned["Equal_Rank"])
    tau, tau_p = kendalltau(aligned["Corr_Rank"], aligned["Equal_Rank"])
    stats = {
        "spearman_rho": round(float(rho), 4),
        "spearman_p": round(float(rho_p), 6),
        "kendall_tau": round(float(tau), 4),
        "kendall_p": round(float(tau_p), 6),
        "mean_abs_shift": round(float(comp["Abs_Rank_Shift"].mean()), 2),
        "max_abs_shift": int(comp["Abs_Rank_Shift"].max()),
        "top5_overlap": len(
            set(comp.nsmallest(5, "Corr_Rank")[ENTITY_COL])
            & set(comp.nsmallest(5, "Equal_Rank")[ENTITY_COL])
        ),
    }

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        FIGURES_DIR.mkdir(parents=True, exist_ok=True)
        comp.to_csv(TABLES_DIR / "03b_saw_correlation_vs_equal_weights.csv", index=False)

        # Grafik perbandingan peringkat Corr vs Equal
        fig, ax = plt.subplots(figsize=(10.5, 6.2))
        y_pos = np.arange(len(comp))
        height = 0.38
        ax.barh(y_pos - height / 2, comp["Corr_SAW_Score"], height, label="Bobot Korelasi Pearson (Objektif)", color="#2C7BB6")
        ax.barh(y_pos + height / 2, comp["Equal_SAW_Score"], height, label="Bobot Rata / Equal (0.25)", color="#FDAE61")
        ax.set_yticks(y_pos)
        ax.set_yticklabels([f"#{r} {s}" for r, s in zip(comp["Corr_Rank"], comp[ENTITY_COL])], fontsize=9)
        ax.invert_yaxis()
        ax.set_xlabel("Skor Preferensi SAW (Vi)", fontsize=10)
        ax.set_ylabel("Sub-Category (Urutan Baseline)", fontsize=10)
        ax.set_title(
            f"Validasi Pembobotan SAW: Bobot Korelasi Objektif vs. Equal Weights\n"
            f"(Spearman rho = {stats['spearman_rho']:.4f}, Top-5 Overlap = {stats['top5_overlap']}/5)",
            fontsize=11.5,
            fontweight="bold",
        )
        ax.legend(loc="lower right", fontsize=9)
        ax.grid(axis="x", linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(FIGURES_DIR / "03b_saw_correlation_vs_equal.png", dpi=FIGURE_DPI)
        plt.close(fig)

        print(
            f"[SAW Validation] Korelasi vs Equal Weights: Spearman rho = {stats['spearman_rho']:.4f}, "
            f"Kendall tau = {stats['kendall_tau']:.4f}, Top-5 Overlap = {stats['top5_overlap']}/5"
        )

    return comp, stats
