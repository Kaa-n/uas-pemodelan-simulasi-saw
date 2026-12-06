import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np
import pandas as pd

from src.config import (
    CRITERIA_CONFIG,
    EXPECTED_MONTHS,
    EXPECTED_SUBCATEGORIES,
    FIGURES_DIR,
    LOSS_SUBCATEGORIES,
    PROCESSED_DIR,
    TABLES_DIR,
)
from src.correlation_weighting import (
    check_multicollinearity,
    compute_correlation_weights,
    compute_inter_criteria_correlation,
)
from src.forecasting import (
    compute_metrics,
    fit_best_exponential_smoothing,
    single_exponential_smoothing,
)
from src.preprocessing import (
    build_entity_summary,
    build_monthly_sales_matrix,
    compute_descriptive_statistics,
    detect_transaction_outliers,
    load_and_clean_data,
    validate_completeness,
)
from src.saw_ranking import (
    compare_correlation_vs_equal_weights,
    compute_saw_ranking,
    run_saw,
)
from src.simulation import (
    run_discount_intervention_simulation,
    run_weight_sensitivity,
)


class TestPreprocessing(unittest.TestCase):
    def test_load_and_clean_data_real(self):
        df = load_and_clean_data()
        self.assertEqual(len(df), 9994)
        self.assertEqual(df["Sub-Category"].nunique(), EXPECTED_SUBCATEGORIES)
        self.assertEqual(str(df["YearMonth"].min()), "2014-01")
        self.assertEqual(str(df["YearMonth"].max()), "2017-12")

    def test_monthly_matrix_and_validation_17x48(self):
        df = load_and_clean_data()
        monthly = build_monthly_sales_matrix(df)
        summary = build_entity_summary(df, monthly_sales=monthly)
        validation = validate_completeness(monthly, summary)

        self.assertEqual(monthly.shape, (EXPECTED_SUBCATEGORIES, EXPECTED_MONTHS))
        self.assertTrue(validation["is_valid"])
        self.assertEqual(validation["subcategories_with_zero_months"], 6)

        desc = compute_descriptive_statistics(df)
        outliers = detect_transaction_outliers(df)
        self.assertEqual(len(desc), 4)
        self.assertEqual(len(outliers), 4)
        self.assertTrue((outliers["Total_Outliers"] >= 0).all())

    def test_validate_completeness_rejects_incomplete_matrix(self):
        bad_monthly = pd.DataFrame(
            np.ones((17, 12)),
            index=[f"S{i}" for i in range(17)],
            columns=[f"2014-{m:02d}" for m in range(1, 13)],
        )
        bad_summary = pd.DataFrame({"Sub-Category": [f"S{i}" for i in range(17)]})
        with self.assertRaises(ValueError):
            validate_completeness(bad_monthly, bad_summary)


class TestForecasting(unittest.TestCase):
    def test_compute_metrics_zero_actual_safe(self):
        actual = np.array([0.0, 100.0, 0.0, 200.0])
        predicted = np.array([0.0, 120.0, 50.0, 180.0])
        metrics = compute_metrics(actual, predicted)
        self.assertFalse(np.isnan(metrics["sMAPE"]))
        self.assertFalse(np.isinf(metrics["sMAPE"]))
        self.assertGreaterEqual(metrics["RMSE"], metrics["MAE"])

    def test_single_exponential_smoothing_zero_init(self):
        series = np.array([0.0, 100.0, 200.0, 150.0, 180.0])
        fitted, fc = single_exponential_smoothing(series, alpha=0.3, steps=1)
        self.assertEqual(len(fitted), len(series))
        self.assertAlmostEqual(fitted[0], 100.0)  # mean([0, 100, 200]) = 100
        self.assertGreater(fc[0], 0.0)

    def test_fit_best_exponential_smoothing_seasonal_series(self):
        t = np.arange(48)
        seasonal_pattern = 500.0 + 10.0 * t + 200.0 * np.sin(2 * np.pi * t / 12.0)
        series = pd.Series(seasonal_pattern, index=[f"M{i}" for i in range(48)])
        res = fit_best_exponential_smoothing(series)
        self.assertIn("Best_Model", res)
        self.assertGreater(res["Forecast_Sales"], 0.0)
        self.assertGreaterEqual(res["RMSE"], 0.0)
        self.assertFalse(np.isnan(res["SES_RMSE"]))
        self.assertFalse(np.isnan(res["Holt_Winters_RMSE"]))


class TestCorrelationWeighting(unittest.TestCase):
    def setUp(self):
        self.dummy = pd.DataFrame(
            {
                "Sub-Category": ["A", "B", "C", "D", "E"],
                "Forecast_Sales": [1000.0, 2000.0, 3000.0, 4000.0, 5000.0],
                "Profit_Margin": [0.05, 0.12, 0.18, 0.25, 0.35],
                "Total_Quantity": [50, 80, 120, 200, 260],
                "Avg_Discount": [0.30, 0.25, 0.15, 0.10, 0.05],
                "Total_Sales": [12000.0, 24000.0, 35000.0, 48000.0, 62000.0],
            }
        )

    def test_weights_sum_to_one_and_positive(self):
        w_df = compute_correlation_weights(self.dummy, save_outputs=False)
        self.assertLess(abs(float(w_df["Weight"].sum()) - 1.0), 1e-6)
        self.assertTrue((w_df["Weight"] > 0.0).all())
        self.assertIn("Spearman_rho", w_df.columns)
        self.assertIn("Pearson_r", w_df.columns)

    def test_inter_criteria_correlation_and_multicollinearity(self):
        corr_mat = compute_inter_criteria_correlation(self.dummy, include_target=True)
        self.assertEqual(corr_mat.shape, (5, 5))
        for col in corr_mat.columns:
            self.assertAlmostEqual(corr_mat.loc[col, col], 1.0, places=4)
        mc = check_multicollinearity(corr_mat, threshold=0.85)
        self.assertTrue(mc["has_high_multicollinearity"])
        self.assertIn("vif", mc)


class TestSawRanking(unittest.TestCase):
    def test_saw_negative_benefit_and_zero_cost_edge_cases(self):
        dummy = pd.DataFrame(
            {
                "Sub-Category": ["LossItem", "MidItem", "BestItem"],
                "Forecast_Sales": [500.0, 1500.0, 3000.0],
                "Profit_Margin": [-0.10, 0.05, 0.30],
                "Total_Quantity": [100, 300, 600],
                "Avg_Discount": [0.30, 0.10, 0.00],
            }
        )
        criteria_types = {k: v["type"] for k, v in CRITERIA_CONFIG.items()}
        weights = {k: 0.25 for k in CRITERIA_CONFIG}
        res = run_saw(dummy, weights, criteria_types)

        for crit in CRITERIA_CONFIG:
            r_col = f"R_{crit}"
            self.assertTrue((res[r_col] >= 0.0).all())
            self.assertTrue((res[r_col] <= 1.0).all())
            self.assertFalse(res[r_col].isna().any())

        self.assertEqual(res.iloc[0]["Sub-Category"], "BestItem")
        self.assertEqual(res.iloc[0]["Rank"], 1)
        self.assertEqual(res.iloc[-1]["Sub-Category"], "LossItem")

    def test_compare_correlation_vs_equal_weights(self):
        dummy = pd.DataFrame(
            {
                "Sub-Category": ["A", "B", "C", "D", "E", "F"],
                "Forecast_Sales": [1000.0, 2000.0, 1500.0, 4000.0, 3500.0, 500.0],
                "Profit_Margin": [-0.05, 0.15, 0.25, 0.10, 0.30, 0.05],
                "Total_Quantity": [100, 250, 400, 300, 200, 80],
                "Avg_Discount": [0.25, 0.15, 0.08, 0.18, 0.05, 0.20],
                "Total_Sales": [15000.0, 28000.0, 22000.0, 52000.0, 46000.0, 9000.0],
            }
        )
        w_df = compute_correlation_weights(dummy, save_outputs=False)
        comp, stats = compare_correlation_vs_equal_weights(dummy, w_df, save_outputs=False)
        self.assertEqual(len(comp), 6)
        self.assertGreaterEqual(stats["spearman_rho"], -1.0)
        self.assertLessEqual(stats["spearman_rho"], 1.0)
        self.assertGreaterEqual(stats["top5_overlap"], 0)


class TestSimulationAndOutputs(unittest.TestCase):
    def test_discount_intervention_and_weight_shift(self):
        dummy = pd.DataFrame(
            {
                "Sub-Category": ["Phones", "Chairs", "Tables", "Bookcases", "Supplies", "Labels"],
                "Forecast_Sales": [5000.0, 4000.0, 3500.0, 2500.0, 1500.0, 500.0],
                "Profit_Margin": [0.14, 0.08, -0.09, -0.03, -0.025, 0.44],
                "Total_Quantity": [3000, 2300, 1200, 850, 650, 1400],
                "Avg_Discount": [0.15, 0.17, 0.26, 0.21, 0.08, 0.07],
                "Total_Sales": [330000.0, 328000.0, 206000.0, 114000.0, 46000.0, 12000.0],
                "Total_Profit": [44500.0, 26500.0, -17700.0, -3470.0, -1189.0, 5546.0],
            }
        )
        w_df = compute_correlation_weights(dummy, save_outputs=False)
        baseline = compute_saw_ranking(dummy, w_df, save_outputs=False)

        w_sim, w_summary = run_weight_sensitivity(dummy, w_df, baseline)
        self.assertEqual(len(w_sim), 6)
        self.assertEqual(len(w_summary), 4)

        d_sim, d_summary = run_discount_intervention_simulation(dummy, w_df, baseline)
        self.assertEqual(len(d_summary), 2)
        tables_row = d_sim[d_sim["Sub-Category"] == "Tables"].iloc[0]
        self.assertAlmostEqual(tables_row["New_Discount"], 0.26 * 0.75, places=4)
        self.assertGreater(tables_row["Score_C1_CeterisParibus"], tables_row["Baseline_Score"])
        self.assertGreater(tables_row["Score_C2_WithMargin"], tables_row["Score_C1_CeterisParibus"])

        non_target = d_sim[~d_sim["Sub-Category"].isin(LOSS_SUBCATEGORIES)].iloc[0]
        self.assertAlmostEqual(non_target["New_Discount"], non_target["Baseline_Discount"], places=4)

    def test_generated_pipeline_outputs_exist(self):
        expected_processed = [
            "monthly_sales_by_subcategory.csv",
            "subcategory_summary_features.csv",
            "forecast_results.csv",
            "correlation_weights.csv",
            "saw_ranking_baseline.csv",
        ]
        for fname in expected_processed:
            fpath = PROCESSED_DIR / fname
            self.assertTrue(fpath.exists(), f"File processed tidak ditemukan: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0)

        expected_tables = [
            "00_descriptive_statistics.csv",
            "00_outlier_detection.csv",
            "00_subcategory_summary.csv",
            "01_forecast_results.csv",
            "02_correlation_weights.csv",
            "02b_inter_criteria_correlation.csv",
            "02c_multicollinearity_vif.csv",
            "03_saw_ranking_baseline.csv",
            "03b_saw_correlation_vs_equal_weights.csv",
            "04_sim_alpha_sensitivity.csv",
            "05_sim_weight_sensitivity.csv",
            "06_sim_discount_intervention.csv",
            "07_sim_summary_spearman.csv",
        ]
        for fname in expected_tables:
            fpath = TABLES_DIR / fname
            self.assertTrue(fpath.exists(), f"File tabel tidak ditemukan: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0)

        expected_figures = [
            "01_historical_sales_top4.png",
            "01b_forecast_actual_vs_predicted.png",
            "02_correlation_weights.png",
            "02b_correlation_heatmap.png",
            "03_saw_final_ranking.png",
            "03b_saw_correlation_vs_equal.png",
            "04_sensitivity_simulation.png",
            "05_discount_intervention_simulation.png",
        ]
        for fname in expected_figures:
            fpath = FIGURES_DIR / fname
            self.assertTrue(fpath.exists(), f"File grafik tidak ditemukan: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
