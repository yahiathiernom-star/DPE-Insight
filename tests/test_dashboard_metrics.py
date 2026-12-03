import unittest

import pandas as pd

from app.metrics import energy_class_counts, monthly_diagnostic_counts, overview_metrics


class OverviewMetricTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            {
                "etiquette_dpe": ["F", "G", "C", None, "X"],
                "code_insee_ban": ["93001", "93001", "93002", None, "93002"],
            }
        )

    def test_counts_diagnostics_classified_fg_and_communes(self):
        metrics = overview_metrics(self.data)
        self.assertEqual(metrics["diagnostics"], 5)
        self.assertEqual(metrics["diagnostics_fg"], 2)
        self.assertEqual(metrics["communes"], 2)

    def test_fg_share_uses_only_exploitable_classes(self):
        metrics = overview_metrics(self.data)
        self.assertEqual(metrics["part_fg_pct"], 66.67)

    def test_fg_share_is_empty_when_no_class_is_exploitable(self):
        data = self.data.assign(etiquette_dpe=[None] * len(self.data))
        self.assertIsNone(overview_metrics(data)["part_fg_pct"])

    def test_energy_class_counts_keep_a_to_g_order_and_zeroes(self):
        result = energy_class_counts(self.data)
        self.assertEqual(result["classe"].tolist(), list("ABCDEFG"))
        self.assertEqual(result["nombre_diagnostics"].tolist(), [0, 0, 1, 0, 0, 1, 1])


class MonthlyAggregationTests(unittest.TestCase):
    def test_aggregates_chronologically_and_preserves_incomplete_month(self):
        data = pd.DataFrame(
            {
                "date_etablissement_dpe": pd.to_datetime(
                    ["2024-02-02", "2024-01-30", "2024-02-18", None]
                ),
                "flag_mois_incomplet": [True, False, True, False],
            }
        )
        result = monthly_diagnostic_counts(data)
        self.assertEqual(result["mois"].tolist(), list(pd.to_datetime(["2024-01-01", "2024-02-01"])))
        self.assertEqual(result["nombre_diagnostics"].tolist(), [1, 2])
        self.assertEqual(result["mois_incomplet"].tolist(), [False, True])


if __name__ == "__main__":
    unittest.main()
