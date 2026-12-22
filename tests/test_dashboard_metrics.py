import unittest

import pandas as pd

from app.metrics import (
    commune_indicators,
    construction_period_indicators,
    energy_class_counts,
    grouped_fg_indicators,
    heating_energy_indicators,
    heating_energy_label_distribution,
    housing_type_indicators,
    monthly_diagnostic_counts,
    overview_metrics,
)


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

    def test_commune_kpi_uses_the_same_validated_and_harmonized_codes_as_the_map(self):
        data = pd.DataFrame(
            {
                "etiquette_dpe": ["F", "G", "C", "A"],
                "code_insee_ban": ["93059", "93066", "93001", "invalid"],
                "commune": ["Pierrefitte", "Saint-Denis", "Commune", "Invalide"],
            }
        )
        self.assertEqual(overview_metrics(data)["communes"], 2)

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
                "etiquette_dpe": ["F", "A", None, "G"],
                "flag_mois_incomplet": [True, False, True, False],
            }
        )
        result = monthly_diagnostic_counts(data)
        self.assertEqual(result["mois"].tolist(), list(pd.to_datetime(["2024-01-01", "2024-02-01"])))
        self.assertEqual(result["nombre_diagnostics"].tolist(), [1, 2])
        self.assertEqual(result["nombre_diagnostics_exploitables"].tolist(), [1, 1])
        self.assertEqual(result["nombre_diagnostics_fg"].tolist(), [0, 1])
        self.assertEqual(result["part_fg_pct"].tolist(), [0.0, 100.0])
        self.assertEqual(result["mois_incomplet"].tolist(), [False, True])


class CommuneIndicatorTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            {
                "code_insee_ban": [
                    "93002", "93002", "93002", "93001", "93001",
                    "93066", "93066", "93059", None, "invalid",
                ],
                "commune": [
                    "Commune B", "Commune B", "Commune B", "Commune A", "Commune A",
                    "Saint-Denis", "Saint-Denis", "Pierrefitte-sur-Seine", "Sans code", "Invalide",
                ],
                "etiquette_dpe": ["G", "F", "C", "G", "D", "B", "C", "F", "G", "F"],
            }
        )

    def test_aggregates_diagnostics_and_harmonizes_existing_commune_mapping(self):
        result = commune_indicators(self.data).set_index("code_insee")
        self.assertEqual(result.loc["93002", "nombre_diagnostics_exploitables"], 3)
        self.assertEqual(result.loc["93002", "nombre_diagnostics"], 3)
        self.assertEqual(result.loc["93002", "nombre_diagnostics_fg"], 2)
        self.assertEqual(result.loc["93066", "nombre_diagnostics_exploitables"], 3)
        self.assertEqual(result.loc["93066", "nombre_diagnostics_fg"], 1)

    def test_communal_share_uses_only_exploitable_classes(self):
        result = commune_indicators(self.data).set_index("code_insee")
        self.assertEqual(result.loc["93002", "part_fg_pct"], 66.67)

    def test_missing_and_invalid_codes_are_excluded(self):
        result = commune_indicators(self.data)
        self.assertNotIn(None, result["code_insee"].tolist())
        self.assertNotIn("invalid", result["code_insee"].tolist())
        self.assertEqual(set(result["code_insee"]), {"93001", "93002", "93066"})

    def test_communes_are_sorted_by_fg_count_then_share_then_code(self):
        result = commune_indicators(self.data)
        self.assertEqual(result["code_insee"].tolist(), ["93002", "93001", "93066"])

    def test_zero_exploitable_classes_produces_missing_share(self):
        data = pd.DataFrame(
            {"code_insee_ban": ["93001"], "etiquette_dpe": [None]}
        )
        result = commune_indicators(data)
        self.assertTrue(pd.isna(result.loc[0, "part_fg_pct"]))
        self.assertEqual(result.loc[0, "nombre_diagnostics_exploitables"], 0)


class HousingCharacteristicMetricTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            {
                "periode_construction": [
                    "1948-1974", "1948-1974", "avant 1948", None, "1948-1974"
                ],
                "energie_chauffage": [
                    "Gaz naturel", "Gaz naturel", "Fioul", None, "Gaz naturel"
                ],
                "type_batiment": ["maison", "maison", "appartement", None, "immeuble"],
                "etiquette_dpe": ["F", "A", "G", "B", None],
            }
        )

    def test_construction_period_uses_a_to_g_denominator_and_order(self):
        result = construction_period_indicators(self.data)
        by_period = result.set_index("periode_construction")
        self.assertEqual(result["periode_construction"].tolist(), [
            "avant 1948", "1948-1974", "Non renseigné"
        ])
        self.assertEqual(by_period.loc["1948-1974", "nombre_diagnostics_exploitables"], 2)
        self.assertEqual(by_period.loc["1948-1974", "nombre_diagnostics_fg"], 1)
        self.assertEqual(by_period.loc["1948-1974", "part_fg_pct"], 50.0)
        self.assertEqual(by_period.loc["Non renseigné", "nombre_diagnostics_exploitables"], 1)

    def test_grouped_fg_metrics_explicitly_handle_missing_categories_and_zero_base(self):
        data = pd.DataFrame(
            {"segment": ["A", "A", "B"], "etiquette_dpe": ["G", "A", None]}
        )
        result = grouped_fg_indicators(data, "segment").set_index("segment")
        self.assertEqual(result.loc["A", "nombre_diagnostics_exploitables"], 2)
        self.assertEqual(result.loc["A", "part_fg_pct"], 50.0)
        self.assertEqual(result.loc["B", "nombre_diagnostics_exploitables"], 0)
        self.assertTrue(pd.isna(result.loc["B", "part_fg_pct"]))

    def test_heating_distribution_uses_each_energy_category_a_to_g_denominator(self):
        result = heating_energy_label_distribution(self.data)
        gas = result[result["energie_chauffage"] == "Gaz naturel"]
        self.assertEqual(gas["nombre_diagnostics_exploitables"].unique().tolist(), [2])
        self.assertEqual(gas["part_pct"].sum(), 100.0)
        self.assertEqual(
            gas.loc[gas["classe"] == "F", "nombre_diagnostics"].iloc[0], 1
        )
        self.assertIn("Non renseigné", result["energie_chauffage"].tolist())

    def test_heating_summary_keeps_total_classifiable_and_fg_counts_by_category(self):
        result = heating_energy_indicators(self.data).set_index("energie_chauffage")
        self.assertEqual(result.loc["Gaz naturel", "nombre_diagnostics"], 3)
        self.assertEqual(result.loc["Gaz naturel", "nombre_diagnostics_exploitables"], 2)
        self.assertEqual(result.loc["Gaz naturel", "nombre_diagnostics_fg"], 1)
        self.assertEqual(result.loc["Gaz naturel", "part_fg_pct"], 50.0)
        self.assertIn("Non renseigné", result.index)

    def test_housing_type_volumes_and_shares_follow_filtered_rows(self):
        result = housing_type_indicators(self.data).set_index("type_batiment")
        self.assertEqual(result.loc["maison", "nombre_diagnostics_fg"], 1)
        self.assertEqual(result.loc["maison", "nombre_diagnostics_exploitables"], 2)
        self.assertEqual(result.loc["maison", "part_fg_pct"], 50.0)
        self.assertEqual(result.loc["immeuble", "nombre_diagnostics_exploitables"], 0)
        self.assertTrue(pd.isna(result.loc["immeuble", "part_fg_pct"]))


if __name__ == "__main__":
    unittest.main()
