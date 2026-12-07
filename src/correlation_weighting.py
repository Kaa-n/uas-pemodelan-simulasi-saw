from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import pearsonr, spearmanr

from src.config import (
    CORRELATION_TARGET,
    CRITERIA_CONFIG,
    FIGURE_DPI,
    FIGURES_DIR,
    PROCESSED_DIR,
    TABLES_DIR,
)


def compute_inter_criteria_correlation(
    decision_df: pd.DataFrame,
    include_target: bool = True,
) -> pd.DataFrame:
    """
    Menghitung matriks korelasi Pearson antar-kriteria (dan variabel target opsional)
    untuk memeriksa potensi multikolinearitas antar-kriteria SAW.
    """
    cols = list(CRITERIA_CONFIG.keys())
    if include_target and CORRELATION_TARGET in decision_df.columns:
        cols = cols + [CORRELATION_TARGET]
    corr_matrix = decision_df[cols].astype(float).corr(method="pearson").round(4)
    return corr_matrix


def check_multicollinearity(corr_matrix: pd.DataFrame, threshold: float = 0.85) -> dict[str, object]:
    """
    Mengevaluasi tingkat multikolinearitas antar-kriteria SAW berdasarkan
    nilai korelasi absolut pasangan kriteria (off-diagonal) dan VIF pendekatan.
    """
    criteria_cols = list(CRITERIA_CONFIG.keys())
    sub_vals = corr_matrix.loc[criteria_cols, criteria_cols].to_numpy(dtype=float, copy=True)
    np.fill_diagonal(sub_vals, 0.0)

    max_abs_r = float(np.max(np.abs(sub_vals)))
    flagged_pairs: list[tuple[str, str, float]] = []
    for i, c1 in enumerate(criteria_cols):
        for j in range(i + 1, len(criteria_cols)):
            c2 = criteria_cols[j]
            val = float(sub_vals[i, j])
            if abs(val) >= threshold:
                flagged_pairs.append((c1, c2, round(val, 4)))

    # Hitung Variance Inflation Factor (VIF) dari invers matriks korelasi kriteria
    vif_map: dict[str, float] = {}
    try:
        full_sub = corr_matrix.loc[criteria_cols, criteria_cols].values.astype(float)
        inv_corr = np.linalg.pinv(full_sub)
        for idx, col in enumerate(criteria_cols):
            vif_map[col] = round(float(inv_corr[idx, idx]), 4)
    except Exception:
        for col in criteria_cols:
            vif_map[col] = np.nan

    return {
        "max_off_diagonal_abs_r": round(max_abs_r, 4),
        "threshold": threshold,
        "has_high_multicollinearity": len(flagged_pairs) > 0,
        "flagged_pairs": flagged_pairs,
        "vif": vif_map,
    }


def plot_correlation_heatmap(
    corr_matrix: pd.DataFrame,
    output_path: Path | None = None,
) -> Path:
    """Menyimpan heatmap matriks korelasi antar-kriteria dan target (300 DPI)."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    save_path = output_path or (FIGURES_DIR / "02b_correlation_heatmap.png")

    fig, ax = plt.subplots(figsize=(8, 6.2))
    sns.heatmap(
        corr_matrix,
        annot=True,
        fmt=".3f",
        cmap="coolwarm",
        center=0.0,
        vmin=-1.0,
        vmax=1.0,
        square=True,
        linewidths=0.6,
        cbar_kws={"label": "Koefisien Korelasi Pearson (r)"},
        ax=ax,
    )
    ax.set_title(
        "Heatmap Korelasi Antar-Kriteria & Uji Multikolinearitas (Pearson r)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    plt.xticks(rotation=25, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    plt.savefig(save_path, dpi=FIGURE_DPI)
    plt.close(fig)
    return save_path


def _plot_correlation_weights(weights_df: pd.DataFrame) -> Path:
    """Menyimpan grafik bobot objektif hasil normalisasi |Pearson r|."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    save_path = FIGURES_DIR / "02_correlation_weights.png"
    plot_df = weights_df.sort_values("Weight", ascending=True)

    fig, ax = plt.subplots(figsize=(9, 5.5))
    bars = ax.barh(
        plot_df["Label"],
        plot_df["Weight"],
        color=sns.color_palette("colorblind", len(plot_df)),
    )
    ax.bar_label(bars, fmt="%.4f", padding=4)
    ax.set_xlabel("Bobot Objektif (W)")
    ax.set_ylabel("Kriteria")
    ax.set_title("Bobot Kriteria dari Korelasi Pearson terhadap Total Sales")
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(save_path, dpi=FIGURE_DPI)
    plt.close(fig)
    return save_path


def compute_correlation_weights(
    decision_df: pd.DataFrame, save_outputs: bool = True
) -> pd.DataFrame:
    """
    Menghitung korelasi Pearson (r_j, p-value) dan pembanding non-parametrik Spearman (rho_j)
    antara setiap kriteria SAW terhadap variabel target (Total_Sales), lalu menormalisasi |r_j|
    menjadi bobot objektif W_j sehingga jumlah total tepat 1.0 (RULLES.md Bagian 3.3).
    """
    if CORRELATION_TARGET not in decision_df.columns:
        raise ValueError(f"Kolom target korelasi '{CORRELATION_TARGET}' tidak ditemukan.")

    target_values = decision_df[CORRELATION_TARGET].values.astype(float)
    rows = []

    for crit, meta in CRITERIA_CONFIG.items():
        if crit not in decision_df.columns:
            raise ValueError(f"Kolom kriteria '{crit}' tidak ditemukan.")
        crit_values = decision_df[crit].values.astype(float)
        r_val, p_val = pearsonr(crit_values, target_values)
        rho_val, rho_p = spearmanr(crit_values, target_values)

        rows.append(
            {
                "Criterion": crit,
                "Label": meta["label"],
                "Type": meta["type"],
                "Pearson_r": round(float(r_val), 4),
                "P_Value": round(float(p_val), 4),
                "Abs_r": round(float(abs(r_val)), 4),
                "Spearman_rho": round(float(rho_val), 4),
                "Spearman_p": round(float(rho_p), 4),
            }
        )

    weights_df = pd.DataFrame(rows)
    total_abs_r = float(weights_df["Abs_r"].sum())
    if total_abs_r == 0.0:
        weights_df["Weight"] = round(1.0 / len(weights_df), 4)
    else:
        raw_weights = weights_df["Abs_r"] / total_abs_r
        weights_df["Weight"] = raw_weights.round(4)

    # Koreksi pembulatan agar sum(Weight) == 1.0000 secara eksak
    diff = round(1.0 - float(weights_df["Weight"].sum()), 4)
    if diff != 0.0:
        idx_max = weights_df["Weight"].idxmax()
        weights_df.loc[idx_max, "Weight"] = round(float(weights_df.loc[idx_max, "Weight"]) + diff, 4)

    # Validasi ketat sesuai RULLES.md Bagian 3.3
    weight_sum = float(weights_df["Weight"].sum())
    if abs(weight_sum - 1.0) >= 1e-6:
        raise ValueError(f"Total bobot tidak memenuhi syarat |sum(W) - 1.0| < 1e-6: {weight_sum}")
    if (weights_df["Weight"] <= 0.0).any():
        raise ValueError("Seluruh bobot kriteria W_j wajib bernilai positif (> 0).")

    corr_matrix = compute_inter_criteria_correlation(decision_df, include_target=True)
    mc_report = check_multicollinearity(corr_matrix)

    if save_outputs:
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        weights_df.to_csv(TABLES_DIR / "02_correlation_weights.csv", index=False)
        weights_df.to_csv(PROCESSED_DIR / "correlation_weights.csv", index=False)
        corr_matrix.to_csv(TABLES_DIR / "02b_inter_criteria_correlation.csv")
        _plot_correlation_weights(weights_df)

        vif_df = pd.DataFrame(
            [{"Criterion": k, "VIF": v} for k, v in mc_report["vif"].items()]
        )
        vif_df.to_csv(TABLES_DIR / "02c_multicollinearity_vif.csv", index=False)

        plot_correlation_heatmap(corr_matrix)

        print(
            f"[Correlation] Bobot objektif (target={CORRELATION_TARGET}, sum={weight_sum:.4f}) "
            f"| Max |r| antar-kriteria = {mc_report['max_off_diagonal_abs_r']:.4f}:"
        )
        for _, row in weights_df.iterrows():
            print(
                f"   - {row['Label']}: r={row['Pearson_r']:+.4f} (p={row['P_Value']:.4f}), "
                f"rho={row['Spearman_rho']:+.4f} -> Bobot W={row['Weight']:.4f}"
            )

    return weights_df
