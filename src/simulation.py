import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import spearmanr

from src.config import (
    CRITERIA_CONFIG,
    DISCOUNT_REDUCTION_RATE,
    ENTITY_COL,
    FIGURE_DPI,
    FIGURES_DIR,
    LOSS_SUBCATEGORIES,
    SIMULATION_ALPHA_VALUES,
    TABLES_DIR,
    WEIGHT_SHIFT_DELTA,
)
from src.forecasting import run_forecasting
from src.saw_ranking import compute_saw_ranking, run_saw

sns.set_theme(style="whitegrid")


def _compute_rank_metrics(
    baseline_df: pd.DataFrame,
    scenario_df: pd.DataFrame,
    scenario_name: str,
) -> dict[str, object]:
    """Menghitung korelasi peringkat Spearman (rho) dan metrik pergeseran peringkat."""
    b_aligned = baseline_df.sort_values(ENTITY_COL).reset_index(drop=True)
    s_aligned = scenario_df.sort_values(ENTITY_COL).reset_index(drop=True)

    rho, p_val = spearmanr(b_aligned["Rank"], s_aligned["Rank"])
    shifts = (b_aligned["Rank"] - s_aligned["Rank"]).abs()

    top1_b = str(baseline_df.sort_values("Rank").iloc[0][ENTITY_COL])
    top1_s = str(scenario_df.sort_values("Rank").iloc[0][ENTITY_COL])
    top5_b = set(baseline_df.nsmallest(5, "Rank")[ENTITY_COL])
    top5_s = set(scenario_df.nsmallest(5, "Rank")[ENTITY_COL])

    return {
        "Scenario": scenario_name,
        "Spearman_rho": round(float(rho), 4),
        "P_Value": round(float(p_val), 6),
        "Mean_Abs_Rank_Shift": round(float(shifts.mean()), 2),
        "Max_Abs_Rank_Shift": int(shifts.max()),
        "Top1_Entity": top1_s,
        "Top1_Same_As_Baseline": top1_b == top1_s,
        "Top5_Overlap": f"{len(top5_b & top5_s)}/5",
    }


def run_alpha_sensitivity(
    monthly_sales: pd.DataFrame,
    entity_summary: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    """
    Skenario A: Menguji sensitivitas peringkat SAW terhadap variasi parameter alpha
    Single Exponential Smoothing (alpha = 0.2, 0.5, 0.8).
    """
    comparison = baseline_saw[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
        columns={"Rank": "Baseline_Rank", "SAW_Score": "Baseline_Score"}
    )
    summary_rows: list[dict[str, object]] = []

    for alpha in SIMULATION_ALPHA_VALUES:
        fc_sim = run_forecasting(monthly_sales, fixed_alpha=alpha, save_outputs=False)
        merged = entity_summary.merge(fc_sim[[ENTITY_COL, "Forecast_Sales"]], on=ENTITY_COL)
        saw_sim = compute_saw_ranking(merged, weights_df, save_outputs=False)

        metrics = _compute_rank_metrics(baseline_saw, saw_sim, f"Skenario A: SES alpha={alpha}")
        summary_rows.append(metrics)
        print(
            f"[Simulasi Skenario A] alpha={alpha} | Spearman rho = {metrics['Spearman_rho']:.4f} | "
            f"Mean Shift = {metrics['Mean_Abs_Rank_Shift']}"
        )

        merged_sim = saw_sim[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
            columns={"Rank": f"Rank_alpha_{alpha}", "SAW_Score": f"Score_alpha_{alpha}"}
        )
        comparison = comparison.merge(merged_sim, on=ENTITY_COL)
        comparison[f"Shift_alpha_{alpha}"] = (
            comparison["Baseline_Rank"] - comparison[f"Rank_alpha_{alpha}"]
        )

    return comparison.sort_values("Baseline_Rank").reset_index(drop=True), summary_rows


def _normalize_weights(weight_dict: dict[str, float]) -> dict[str, float]:
    """Menormalisasi kamus bobot agar tepat berjumlah 1.0."""
    clipped = {k: max(0.01, float(v)) for k, v in weight_dict.items()}
    total = sum(clipped.values())
    return {k: v / total for k, v in clipped.items()}


def run_weight_sensitivity(
    decision_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    """
    Skenario B: Menguji stabilitas peringkat SAW terhadap:
      1. Pergeseran bobot kriteria utama +/- 15% (dengan redistribusi proporsional).
      2. Pergeseran kebijakan bisnis: Mode Ekspansi Volume (C1, C3 +15%) vs.
         Mode Efisiensi Margin (C2, C4 +15%).
    """
    comparison = baseline_saw[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
        columns={"Rank": "Baseline_Rank", "SAW_Score": "Baseline_Score"}
    )
    criteria_types = {crit: meta["type"] for crit, meta in CRITERIA_CONFIG.items()}
    base_weights = dict(zip(weights_df["Criterion"], weights_df["Weight"]))
    top_crit = weights_df.sort_values("Weight", ascending=False).iloc[0]["Criterion"]

    scenarios: list[tuple[str, dict[str, float]]] = []

    # 1. Boost kriteria utama +15% & Reduce -15%
    for label, delta in [
        ("Boost_TopCrit_+15%", WEIGHT_SHIFT_DELTA),
        ("Reduce_TopCrit_-15%", -WEIGHT_SHIFT_DELTA),
    ]:
        w_mod = base_weights.copy()
        old_w = w_mod[top_crit]
        new_w = float(np.clip(old_w + delta, 0.05, 0.85))
        other_sum = sum(v for k, v in w_mod.items() if k != top_crit)
        for k in w_mod:
            if k == top_crit:
                w_mod[k] = new_w
            else:
                w_mod[k] = w_mod[k] * (1.0 - new_w) / other_sum
        scenarios.append((label, w_mod))

    # 2. Mode Ekspansi Volume (C1 Forecast_Sales & C3 Total_Quantity +15%)
    vol_w = base_weights.copy()
    vol_w["Forecast_Sales"] += WEIGHT_SHIFT_DELTA / 2.0
    vol_w["Total_Quantity"] += WEIGHT_SHIFT_DELTA / 2.0
    vol_w["Profit_Margin"] = max(0.05, vol_w["Profit_Margin"] - WEIGHT_SHIFT_DELTA / 2.0)
    vol_w["Avg_Discount"] = max(0.05, vol_w["Avg_Discount"] - WEIGHT_SHIFT_DELTA / 2.0)
    scenarios.append(("Mode_Ekspansi_Volume", _normalize_weights(vol_w)))

    # 3. Mode Efisiensi Margin (C2 Profit_Margin & C4 Avg_Discount +15%)
    margin_w = base_weights.copy()
    margin_w["Profit_Margin"] += WEIGHT_SHIFT_DELTA / 2.0
    margin_w["Avg_Discount"] += WEIGHT_SHIFT_DELTA / 2.0
    margin_w["Forecast_Sales"] = max(0.05, margin_w["Forecast_Sales"] - WEIGHT_SHIFT_DELTA / 2.0)
    margin_w["Total_Quantity"] = max(0.05, margin_w["Total_Quantity"] - WEIGHT_SHIFT_DELTA / 2.0)
    scenarios.append(("Mode_Efisiensi_Margin", _normalize_weights(margin_w)))

    summary_rows: list[dict[str, object]] = []
    for label, w_dict in scenarios:
        saw_sim = run_saw(decision_df, w_dict, criteria_types, entity_col=ENTITY_COL)
        metrics = _compute_rank_metrics(baseline_saw, saw_sim, f"Skenario B: {label}")
        summary_rows.append(metrics)
        print(
            f"[Simulasi Skenario B] {label} | Spearman rho = {metrics['Spearman_rho']:.4f} | "
            f"Mean Shift = {metrics['Mean_Abs_Rank_Shift']}"
        )

        comparison = comparison.merge(
            saw_sim[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
                columns={"Rank": f"Rank_{label}", "SAW_Score": f"Score_{label}"}
            ),
            on=ENTITY_COL,
        )
        comparison[f"Shift_{label}"] = (
            comparison["Baseline_Rank"] - comparison[f"Rank_{label}"]
        )

    return comparison.sort_values("Baseline_Rank").reset_index(drop=True), summary_rows


def run_discount_intervention_simulation(
    decision_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
    target_subcategories: list[str] = LOSS_SUBCATEGORIES,
    reduction_rate: float = DISCOUNT_REDUCTION_RATE,
) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    """
    Skenario C: Simulasi intervensi kebijakan bisnis berupa pengurangan diskon sebesar 25%
    pada sub-kategori yang mengalami kerugian (Tables, Bookcases, Supplies).
    Menghitung dua varian transparan:
      - C1 (Ceteris Paribus): Penurunan langsung kriteria Cost Avg_Discount sebesar 25%.
      - C2 (Dampak Margin Akuntansi): Penurunan diskon 25% pada volume unit tetap menaikkan
        realisasi harga jual bersih Sales' = Sales * (1 - d') / (1 - d) sehingga Profit_Margin ikut membaik.
    """
    criteria_types = {crit: meta["type"] for crit, meta in CRITERIA_CONFIG.items()}
    weight_map = dict(zip(weights_df["Criterion"], weights_df["Weight"]))
    mask = decision_df[ENTITY_COL].isin(target_subcategories)

    # Varian C1: Diskon -25% murni pada kriteria C4 (ceteris paribus)
    df_c1 = decision_df.copy()
    df_c1.loc[mask, "Avg_Discount"] = df_c1.loc[mask, "Avg_Discount"] * (1.0 - reduction_rate)
    saw_c1 = run_saw(df_c1, weight_map, criteria_types, entity_col=ENTITY_COL)
    metrics_c1 = _compute_rank_metrics(
        baseline_saw, saw_c1, "Skenario C1: Diskon -25% (Ceteris Paribus)"
    )

    # Varian C2: Diskon -25% + dampak akuntansi pada realisasi Sales & Profit_Margin
    df_c2 = decision_df.copy()
    d_old = df_c2.loc[mask, "Avg_Discount"]
    d_new = d_old * (1.0 - reduction_rate)
    price_multiplier = (1.0 - d_new) / (1.0 - d_old)
    new_sales = df_c2.loc[mask, "Total_Sales"] * price_multiplier
    delta_revenue = new_sales - df_c2.loc[mask, "Total_Sales"]
    new_profit = df_c2.loc[mask, "Total_Profit"] + delta_revenue
    df_c2.loc[mask, "Avg_Discount"] = d_new
    df_c2.loc[mask, "Profit_Margin"] = new_profit / new_sales
    saw_c2 = run_saw(df_c2, weight_map, criteria_types, entity_col=ENTITY_COL)
    metrics_c2 = _compute_rank_metrics(
        baseline_saw, saw_c2, "Skenario C2: Diskon -25% + Pemulihan Margin"
    )

    print(
        f"[Simulasi Skenario C1] Diskon -25% (Ceteris Paribus) pada {target_subcategories} | "
        f"Spearman rho = {metrics_c1['Spearman_rho']:.4f}"
    )
    print(
        f"[Simulasi Skenario C2] Diskon -25% + Margin pada {target_subcategories} | "
        f"Spearman rho = {metrics_c2['Spearman_rho']:.4f}"
    )

    comp = baseline_saw[[ENTITY_COL, "Profit_Margin", "Avg_Discount", "SAW_Score", "Rank"]].rename(
        columns={
            "Profit_Margin": "Baseline_Margin",
            "Avg_Discount": "Baseline_Discount",
            "SAW_Score": "Baseline_Score",
            "Rank": "Baseline_Rank",
        }
    )
    comp["Target_Intervensi"] = comp[ENTITY_COL].isin(target_subcategories)

    comp = comp.merge(
        saw_c1[[ENTITY_COL, "Avg_Discount", "SAW_Score", "Rank"]].rename(
            columns={
                "Avg_Discount": "New_Discount",
                "SAW_Score": "Score_C1_CeterisParibus",
                "Rank": "Rank_C1_CeterisParibus",
            }
        ),
        on=ENTITY_COL,
    )
    comp["Shift_C1"] = comp["Baseline_Rank"] - comp["Rank_C1_CeterisParibus"]

    comp = comp.merge(
        saw_c2[[ENTITY_COL, "Profit_Margin", "SAW_Score", "Rank"]].rename(
            columns={
                "Profit_Margin": "New_Margin_C2",
                "SAW_Score": "Score_C2_WithMargin",
                "Rank": "Rank_C2_WithMargin",
            }
        ),
        on=ENTITY_COL,
    )
    comp["Shift_C2"] = comp["Baseline_Rank"] - comp["Rank_C2_WithMargin"]

    for col in ["Baseline_Margin", "Baseline_Discount", "New_Discount", "New_Margin_C2"]:
        comp[col] = comp[col].round(4)

    return comp.sort_values("Baseline_Rank").reset_index(drop=True), [metrics_c1, metrics_c2]


def generate_visualizations(
    monthly_sales: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
    weight_sim_df: pd.DataFrame,
    discount_sim_df: pd.DataFrame,
) -> None:
    """Menghasilkan seluruh grafik beresolusi 300 DPI ke outputs/figures/."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    cb_palette = sns.color_palette("colorblind")

    # Grafik 1: Tren Historis 48 Bulan untuk Top 4 Sub-Category Prioritas
    top4_cats = baseline_saw.head(4)[ENTITY_COL].tolist()
    fig, ax = plt.subplots(figsize=(11, 5))
    for idx, cat in enumerate(top4_cats):
        ax.plot(
            monthly_sales.columns,
            monthly_sales.loc[cat].values,
            marker="o",
            markersize=3,
            linewidth=1.8,
            color=cb_palette[idx],
            label=cat,
        )
    ax.set_xticks(monthly_sales.columns[::4])
    ax.tick_params(axis="x", rotation=45)
    ax.set_title(
        "Tren Penjualan Bulanan Aktual (Jan 2014 – Des 2017) pada Top 4 Sub-Category Prioritas SAW",
        fontsize=12,
        fontweight="bold",
    )
    ax.set_xlabel("Periode Bulanan (YYYY-MM)", fontsize=10)
    ax.set_ylabel("Total Penjualan Bulanan (USD)", fontsize=10)
    ax.legend(loc="upper left", frameon=True)
    ax.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "01_historical_sales_top4.png", dpi=FIGURE_DPI)
    plt.close(fig)

    # Grafik 2: Bobot Objektif Hasil Korelasi Pearson
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    colors_w = [cb_palette[i] for i in range(len(weights_df))]
    bars = ax.bar(weights_df["Label"], weights_df["Weight"], color=colors_w, edgecolor="#222222", linewidth=0.6)
    for bar, w in zip(bars, weights_df["Weight"]):
        ax.annotate(
            f"{w:.2%}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )
    ax.set_ylim(0, max(weights_df["Weight"]) * 1.22)
    ax.set_title(
        "Bobot Objektif Kriteria SAW Berdasarkan Korelasi Pearson terhadap Total Sales",
        fontsize=11.5,
        fontweight="bold",
    )
    ax.set_xlabel("Kriteria Keputusan", fontsize=10)
    ax.set_ylabel("Bobot Objektif (W_j, Total = 1.00)", fontsize=10)
    ax.tick_params(axis="x", rotation=12)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "02_correlation_weights.png", dpi=FIGURE_DPI)
    plt.close(fig)

    # Grafik 3: Peringkat Akhir SAW (17 Sub-Category)
    fig, ax = plt.subplots(figsize=(10.5, 6.5))
    y_pos = np.arange(len(baseline_saw))
    bar_colors = [
        "#1B9E77" if r <= 5 else ("#D95F02" if cat in LOSS_SUBCATEGORIES else "#386CB0")
        for r, cat in zip(baseline_saw["Rank"], baseline_saw[ENTITY_COL])
    ]
    ax.barh(y_pos, baseline_saw["SAW_Score"], color=bar_colors, edgecolor="#222222", linewidth=0.5)
    for idx, row in baseline_saw.iterrows():
        ax.text(
            row["SAW_Score"] + 0.008,
            idx,
            f"#{row['Rank']} ({row['SAW_Score']:.4f})",
            va="center",
            fontsize=8.5,
            fontweight="bold" if row["Rank"] <= 5 else "normal",
        )
    from matplotlib.patches import Patch

    ax.set_yticks(y_pos)
    ax.set_yticklabels(baseline_saw[ENTITY_COL], fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlim(0, max(baseline_saw["SAW_Score"]) * 1.2)
    ax.set_title(
        "Peringkat Prioritas Baseline 17 Sub-Category (Hybrid ES + Korelasi + SAW)",
        fontsize=12,
        fontweight="bold",
    )
    ax.set_xlabel("Skor Preferensi Akhir SAW (V_i)", fontsize=10)
    ax.set_ylabel("Sub-Category Produk", fontsize=10)
    ax.legend(
        handles=[
            Patch(facecolor="#1B9E77", edgecolor="#222222", label="Top 5 Prioritas"),
            Patch(facecolor="#386CB0", edgecolor="#222222", label="Prioritas Menengah–Bawah (Profit Positif)"),
            Patch(facecolor="#D95F02", edgecolor="#222222", label="Sub-Category Merugi (Margin Negatif)"),
        ],
        loc="lower right",
        fontsize=8.5,
        framealpha=0.92,
    )
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "03_saw_final_ranking.png", dpi=FIGURE_DPI)
    plt.close(fig)

    # Grafik 4: Sensitivitas Pergeseran Bobot +/- 15% pada Top 8 Produk
    sim_plot = weight_sim_df.head(8).melt(
        id_vars=[ENTITY_COL],
        value_vars=[
            "Baseline_Score",
            "Score_Boost_TopCrit_+15%",
            "Score_Reduce_TopCrit_-15%",
            "Score_Mode_Ekspansi_Volume",
            "Score_Mode_Efisiensi_Margin",
        ],
        var_name="Skenario",
        value_name="Skor_SAW",
    )
    label_map = {
        "Baseline_Score": "Baseline",
        "Score_Boost_TopCrit_+15%": "Boost Top-Crit +15%",
        "Score_Reduce_TopCrit_-15%": "Reduce Top-Crit -15%",
        "Score_Mode_Ekspansi_Volume": "Ekspansi Volume",
        "Score_Mode_Efisiensi_Margin": "Efisiensi Margin",
    }
    sim_plot["Skenario"] = sim_plot["Skenario"].map(label_map)
    fig, ax = plt.subplots(figsize=(12, 5.8))
    sns.barplot(data=sim_plot, x=ENTITY_COL, y="Skor_SAW", hue="Skenario", palette="colorblind", ax=ax)
    ax.set_ylim(0, max(sim_plot["Skor_SAW"]) * 1.18)
    ax.set_title(
        "Simulasi Skenario B: Sensitivitas Skor SAW terhadap Pergeseran Bobot (+/-15% & Mode Kebijakan)",
        fontsize=11.5,
        fontweight="bold",
        pad=26,
    )
    ax.set_xlabel("Sub-Category (Top 8 Baseline)", fontsize=10)
    ax.set_ylabel("Skor Preferensi SAW (V_i)", fontsize=10)
    ax.tick_params(axis="x", rotation=18)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.07),
        ncol=5,
        fontsize=8.5,
        frameon=True,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "04_sensitivity_simulation.png", dpi=FIGURE_DPI)
    plt.close(fig)

    # Grafik 5: Skenario C — Dampak Intervensi Diskon -25% pada Sub-Category Merugi
    target_df = discount_sim_df[discount_sim_df["Target_Intervensi"]].copy().reset_index(drop=True)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.0))

    x_t = np.arange(len(target_df))
    w = 0.26
    b1 = axes[0].bar(x_t - w, target_df["Baseline_Score"], width=w, label="Baseline", color="#4C72B0")
    b2 = axes[0].bar(x_t, target_df["Score_C1_CeterisParibus"], width=w, label="C1: Diskon -25%", color="#DD8452")
    b3 = axes[0].bar(x_t + w, target_df["Score_C2_WithMargin"], width=w, label="C2: Diskon -25% + Margin", color="#55A868")
    for bars_grp in (b1, b2, b3):
        for bar in bars_grp:
            axes[0].text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.008,
                f"{bar.get_height():.3f}",
                ha="center",
                va="bottom",
                fontsize=7.5,
            )
    axes[0].set_ylim(0, max(target_df["Score_C2_WithMargin"].max(), target_df["Score_C1_CeterisParibus"].max()) * 1.22)
    axes[0].set_xticks(x_t)
    axes[0].set_xticklabels(target_df[ENTITY_COL], fontsize=10)
    axes[0].set_ylabel("Skor Preferensi SAW (V_i)", fontsize=10)
    axes[0].set_xlabel("Sub-Category Merugi", fontsize=10)
    axes[0].set_title("Perubahan Skor SAW pada Sub-Category Intervensi", fontsize=10.5, fontweight="bold")
    axes[0].legend(loc="upper right", fontsize=8.5)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)

    r1 = axes[1].bar(x_t - w, target_df["Baseline_Rank"], width=w, label="Baseline Rank", color="#4C72B0")
    r2 = axes[1].bar(x_t, target_df["Rank_C1_CeterisParibus"], width=w, label="C1 Rank", color="#DD8452")
    r3 = axes[1].bar(x_t + w, target_df["Rank_C2_WithMargin"], width=w, label="C2 Rank", color="#55A868")
    for bars_grp in (r1, r2, r3):
        for bar in bars_grp:
            axes[1].text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() - 0.5,
                f"#{int(bar.get_height())}",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
            )
    axes[1].set_ylim(18.5, 0)
    axes[1].set_xticks(x_t)
    axes[1].set_xticklabels(target_df[ENTITY_COL], fontsize=10)
    axes[1].set_ylabel("Peringkat SAW (1 = Terbaik)", fontsize=10)
    axes[1].set_xlabel("Sub-Category Merugi", fontsize=10)
    axes[1].set_title("Pergeseran Peringkat SAW (Lebih Tinggi/Naik = Lebih Baik)", fontsize=10.5, fontweight="bold")
    axes[1].legend(loc="lower left", fontsize=8.5)
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle(
        "Simulasi Skenario C: Dampak Pengurangan Diskon 25% pada Sub-Category Merugi (Tables, Bookcases, Supplies)",
        fontsize=12,
        fontweight="bold",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(FIGURES_DIR / "05_discount_intervention_simulation.png", dpi=FIGURE_DPI)
    plt.close(fig)


def run_simulations(
    monthly_sales: pd.DataFrame,
    entity_summary: pd.DataFrame,
    forecast_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    decision_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Menjalankan seluruh skenario simulasi What-If (A: variasi alpha, B: pergeseran bobot +/-15%
    & mode kebijakan, C: intervensi diskon -25% pada sub-kategori merugi) serta mengekspor
    seluruh tabel dan grafik 300 DPI.
    """
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    alpha_sim, alpha_summary = run_alpha_sensitivity(
        monthly_sales, entity_summary, weights_df, baseline_saw
    )
    weight_sim, weight_summary = run_weight_sensitivity(
        decision_df, weights_df, baseline_saw
    )
    discount_sim, discount_summary = run_discount_intervention_simulation(
        decision_df, weights_df, baseline_saw
    )

    summary_df = pd.DataFrame(alpha_summary + weight_summary + discount_summary)

    alpha_sim.to_csv(TABLES_DIR / "04_sim_alpha_sensitivity.csv", index=False)
    weight_sim.to_csv(TABLES_DIR / "05_sim_weight_sensitivity.csv", index=False)
    discount_sim.to_csv(TABLES_DIR / "06_sim_discount_intervention.csv", index=False)
    summary_df.to_csv(TABLES_DIR / "07_sim_summary_spearman.csv", index=False)

    generate_visualizations(
        monthly_sales, weights_df, baseline_saw, weight_sim, discount_sim
    )
    print(f"[Simulation] Selesai: 4 tabel simulasi & grafik 300 DPI disimpan di {FIGURES_DIR}")
    return alpha_sim, weight_sim, discount_sim
