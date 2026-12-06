import unittest
import numpy as np
import pandas as pd
from src.correlation_weighting import compute_correlation_weights
from src.saw_ranking import compute_saw_ranking


class TestPipeline(unittest.TestCase):
    def test_weights_sum_to_one(self):
        dummy = pd.DataFrame({
            "Sub-Category": ["A", "B", "C", "D"],
            "Forecast_Sales": [1000, 2000, 3000, 4000],
            "Mean_Profit": [10, 20, 30, 50],
            "Total_Quantity": [50, 80, 120, 200],
            "Mean_Discount": [0.3, 0.2, 0.1, 0.05],
            "Total_Profit": [500, 1600, 3600, 10000],
        })
        w_df = compute_correlation_weights(dummy, save_outputs=False)
        self.assertTrue(np.isclose(w_df["Weight"].sum(), 1.0, atol=1e-3))

    def test_saw_ranking_order(self):
        dummy = pd.DataFrame({
            "Sub-Category": ["Low", "High"],
            "Forecast_Sales": [100, 500],
            "Mean_Profit": [5, 50],
            "Total_Quantity": [10, 100],
            "Mean_Discount": [0.4, 0.1],
        })
        w_df = pd.DataFrame({
            "Criterion": ["Forecast_Sales", "Mean_Profit", "Total_Quantity", "Mean_Discount"],
            "Weight": [0.25, 0.25, 0.25, 0.25],
        })
        res = compute_saw_ranking(dummy, w_df, save_outputs=False)
        self.assertEqual(res.iloc[0]["Sub-Category"], "High")
        self.assertEqual(res.iloc[0]["Rank"], 1)


if __name__ == "__main__":
    unittest.main()
