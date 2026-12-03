import tempfile
import unittest
from pathlib import Path

import pandas as pd

from app.data import load_dashboard_data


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
                    "unused_large_field": ["ignored"],
                }
            ).to_csv(path, index=False, compression="gzip")

            result = load_dashboard_data(path)

        self.assertEqual(result.loc[0, "code_insee_ban"], "093001")
        self.assertEqual(int(result.loc[0, "annee_dpe"]), 2024)
        self.assertNotIn("unused_large_field", result.columns)

    def test_missing_file_raises_clear_error(self):
        with self.assertRaisesRegex(FileNotFoundError, "introuvable"):
            load_dashboard_data(Path("missing-dpe-file.csv.gz"))


if __name__ == "__main__":
    unittest.main()
