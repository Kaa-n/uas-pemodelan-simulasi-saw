import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import spearmanr
from src.config import (
    ENTITY_COL,
    CRITERIA_CONFIG,
    SIMULATION_ALPHA_VALUES,
    WEIGHT_SHIFT_DELTA,
    TABLES_DIR,
    FIGURES_DIR,
)
from src.forecasting import run_forecasting
from src.saw_ranking import compute_saw_ranking

sns.set_theme(style="whitegrid")


def run_alpha_sensitivity(
    monthly_sales: pd.DataFrame,
    entity_summary: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
) -> pd.DataFrame:
    """Skenario 1: Menguji sensitivitas peringkat SAW terhadap variasi parameter alpha SES."""
    comparison = baseline_saw[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
        columns={"Rank": "Baseline_Rank", "SAW_Score": "Baseline_Score"}
    )

    for alpha in SIMULATION_ALPHA_VALUES:
        fc_sim = run_forecasting(monthly_sales, fixed_alpha=alpha, save_outputs=False)
        merged = entity_summary.merge(fc_sim[[ENTITY_COL, "Forecast_Sales"]], on=ENTITY_COL)
        saw_sim = compute_saw_ranking(merged, weights_df, save_outputs=False)
        comparison = comparison.merge(
            saw_sim[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
                columns={"Rank": f"Rank_alpha_{alpha}", "SAW_Score": f"Score_alpha_{alpha}"}
            ),
            on=ENTITY_COL,
        )
    return comparison


def run_weight_sensitivity(
    decision_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
) -> pd.DataFrame:
    """Skenario 2: Menguji stabilitas peringkat SAW jika bobot kriteria utama digeser +/- 15%."""
    comparison = baseline_saw[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
        columns={"Rank": "Baseline_Rank", "SAW_Score": "Baseline_Score"}
    )
    top_crit = weights_df.sort_values("Weight", ascending=False).iloc[0]["Criterion"]

    for label, delta in [("Boost_TopCrit_+15%", WEIGHT_SHIFT_DELTA), ("Reduce_TopCrit_-15%", -WEIGHT_SHIFT_DELTA)]:
        w_mod = weights_df.copy()
        idx_top = w_mod[w_mod["Criterion"] == top_crit].index[0]
        old_w = w_mod.loc[idx_top, "Weight"]
        new_w = np.clip(old_w + delta, 0.05, 0.85)
        actual_delta = new_w - old_w

        # Redistribusi proporsional ke kriteria lain agar total tetap 1.0
        other_mask = w_mod["Criterion"] != top_crit
        other_sum = w_mod.loc[other_mask, "Weight"].sum()
        w_mod.loc[other_mask, "Weight"] = w_mod.loc[other_mask, "Weight"] * (1.0 - new_w) / other_sum
        w_mod.loc[idx_top, "Weight"] = new_w

        saw_sim = compute_saw_ranking(decision_df, w_mod, save_outputs=False)
        rho, _ = spearmanr(
            comparison.sort_values(ENTITY_COL)["Baseline_Rank"],
            saw_sim.sort_values(ENTITY_COL)["Rank"],
        )
        print(f"[Simulation] {label} ({top_crit}: {old_w:.2f} -> {new_w:.2f}) | Spearman Rank Corr = {rho:.4f}")

        comparison = comparison.merge(
            saw_sim[[ENTITY_COL, "Rank", "SAW_Score"]].rename(
                columns={"Rank": f"Rank_{label}", "SAW_Score": f"Score_{label}"}
            ),
            on=ENTITY_COL,
        )
    return comparison


def generate_visualizations(
    monthly_sales: pd.DataFrame,
    forecast_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
    weight_sim_df: pd.DataFrame,
) -> None:
    """Menghasilkan 4 grafik siap pakai untuk laporan PDF dan slide presentasi."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # Grafik 1: Tren Historis 48 Bulan untuk Top 4 Sub-Category
    top4_cats = baseline_saw.head(4)[ENTITY_COL].tolist()
    plt.figure(figsize=(11, 5))
    for cat in top4_cats:
        plt.plot(monthly_sales.columns, monthly_sales.loc[cat].values, marker="o", markersize=3, label=cat)
    plt.xticks(monthly_sales.columns[::4], rotation=45)
    plt.title("Tren Penjualan Bulanan (2014-2017) - Top 4 Sub-Category Prioritas")
    plt.xlabel("Bulan")
    plt.ylabel("Total Penjualan (USD)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "01_historical_sales_top4.png", dpi=200)
    plt.close()

    # Grafik 2: Bobot Objektif Hasil Korelasi Pearson
    plt.figure(figsize=(8, 4.5))
    bars = sns.barplot(data=weights_df, x="Label", y="Weight", palette="Blues_d")
    for bar, w in zip(bars.patches, weights_df["Weight"]):
        bars.annotate(f"{w:.1%}", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                      ha="center", va="bottom", fontweight="bold")
    plt.ylim(0, max(weights_df["Weight"]) * 1.2)
    plt.title("Bobot Objektif Kriteria SAW Berdasarkan Korelasi Pearson")
    plt.xlabel("Kriteria Evaluasi")
    plt.ylabel("Bobot (W)")
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "02_correlation_weights.png", dpi=200)
    plt.close()

    # Grafik 3: Peringkat Akhir SAW (17 Sub-Category)
    plt.figure(figsize=(10, 6))
    sns.barplot(data=baseline_saw, x="SAW_Score", y=ENTITY_COL, palette="viridis")
    for idx, row in baseline_saw.iterrows():
        plt.text(row["SAW_Score"] + 0.01, idx, f"#{row['Rank']} ({row['SAW_Score']:.3f})", va="center", fontsize=9)
    plt.xlim(0, max(baseline_saw["SAW_Score"]) * 1.18)
    plt.title("Peringkat Prioritas Sub-Category Produk (Metode Hybrid ES + Korelasi + SAW)")
    plt.xlabel("Skor Preferensi SAW (Vi)")
    plt.ylabel("Sub-Category")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "03_saw_final_ranking.png", dpi=200)
    plt.close()

    # Grafik 4: Perbandingan Skor SAW Baseline vs Simulasi Pergeseran Bobot
    sim_plot = weight_sim_df.head(8).melt(
        id_vars=[ENTITY_COL],
        value_vars=["Baseline_Score", "Score_Boost_TopCrit_+15%", "Score_Reduce_TopCrit_-15%"],
        var_name="Skenario",
        value_name="Skor_SAW",
    )
    plt.figure(figsize=(10, 5))
    sns.barplot(data=sim_plot, x=ENTITY_COL, y="Skor_SAW", hue="Skenario", palette="Set2")
    plt.title("Analisis Sensitivitas What-If: Dampak Pergeseran Bobot (+/-15%) pada Top 8 Produk")
    plt.xlabel("Sub-Category")
    plt.ylabel("Skor Preferensi SAW")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "04_sensitivity_simulation.png", dpi=200)
    plt.close()


def run_simulations(
    monthly_sales: pd.DataFrame,
    entity_summary: pd.DataFrame,
    forecast_df: pd.DataFrame,
    weights_df: pd.DataFrame,
    decision_df: pd.DataFrame,
    baseline_saw: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Menjalankan seluruh skenario simulasi dan menyimpan tabel serta grafik."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    alpha_sim = run_alpha_sensitivity(monthly_sales, entity_summary, weights_df, baseline_saw)
    weight_sim = run_weight_sensitivity(decision_df, weights_df, baseline_saw)

    alpha_sim.to_csv(TABLES_DIR / "04_sim_alpha_sensitivity.csv", index=False)
    weight_sim.to_csv(TABLES_DIR / "05_sim_weight_sensitivity.csv", index=False)

    generate_visualizations(monthly_sales, forecast_df, weights_df, baseline_saw, weight_sim)
    print(f"[Simulation] Selesai: Tabel simulasi & 4 grafik disimpan di {FIGURES_DIR}")
    return alpha_sim, weight_sim
