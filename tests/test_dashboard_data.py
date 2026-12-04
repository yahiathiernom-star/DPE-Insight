import tempfile
import unittest
from pathlib import Path

import pandas as pd

from app.data import (
    ALL_VALUES,
    MISSING_VALUES,
    filter_dashboard_data,
    load_dashboard_data,
)


class LoadDashboardDataTests(unittest.TestCase):
    def test_reads_dashboard_columns_and_preserves_insee_code(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv.gz"
            pd.DataFrame(
                {
                    "numero_dpe": ["id-1"],
                    "date_etablissement_dpe": ["2024-06-15"],
                    "code_insee_ban": ["093001"],
                    "commune": ["Commune"],
                    "periode_construction": ["1948-1974"],
                    "energie_chauffage": ["Gaz naturel"],
                    "unused_large_field": ["ignored"],
                }
            ).to_csv(path, index=False, compression="gzip")

            result = load_dashboard_data(path)

        self.assertEqual(result.loc[0, "code_insee_ban"], "093001")
        self.assertEqual(int(result.loc[0, "annee_dpe"]), 2024)
        self.assertEqual(result.loc[0, "periode_construction"], "1948-1974")
        self.assertEqual(result.loc[0, "energie_chauffage"], "Gaz naturel")
        self.assertNotIn("unused_large_field", result.columns)

    def test_missing_file_raises_clear_error(self):
        with self.assertRaisesRegex(FileNotFoundError, "introuvable"):
            load_dashboard_data(Path("missing-dpe-file.csv.gz"))


class FilterDashboardDataTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            {
                "annee_dpe": [2023, 2024, 2024, pd.NA],
                "type_batiment": ["maison", "appartement", None, "maison"],
            }
        )

    def test_filters_by_year_and_building_type_together(self):
        result = filter_dashboard_data(
            self.data, years=[2024], building_types=["appartement"]
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["annee_dpe"], 2024)

    def test_all_option_and_missing_values_are_supported(self):
        all_rows = filter_dashboard_data(
            self.data, years=[ALL_VALUES], building_types=[ALL_VALUES]
        )
        missing_rows = filter_dashboard_data(
            self.data, years=[MISSING_VALUES], building_types=["maison"]
        )
        missing_types = filter_dashboard_data(
            self.data, years=[ALL_VALUES], building_types=[MISSING_VALUES]
        )
        self.assertEqual(len(all_rows), 4)
        self.assertEqual(len(missing_rows), 1)
        self.assertEqual(len(missing_types), 1)

    def test_empty_selection_returns_no_rows(self):
        result = filter_dashboard_data(self.data, years=[], building_types=[ALL_VALUES])
        self.assertTrue(result.empty)


if __name__ == "__main__":
    unittest.main()
