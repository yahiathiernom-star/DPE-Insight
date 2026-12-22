import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from app.data import filter_dashboard_data, load_dashboard_data
from app.geography import join_commune_indicators_to_geojson
from app.metrics import commune_indicators


ROOT = Path(__file__).resolve().parents[1]
GEOJSON_PATH = ROOT / "data" / "geo" / "communes_93.geojson"


def feature(code: str, name: str = "Commune") -> dict:
    return {
        "type": "Feature",
        "properties": {
            "code_insee": code,
            "nom_officiel": name,
            "code_insee_du_departement": "93",
        },
        "geometry": {
            "type": "MultiPolygon",
            "coordinates": [[[[0, 0], [1, 0], [1, 1], [0, 0]]]],
        },
    }


def indicators(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(
        [(code, name, classifiable, classifiable, fg, share)
         for code, name, classifiable, fg, share in rows],
        columns=[
            "code_insee",
            "commune",
            "nombre_diagnostics",
            "nombre_diagnostics_exploitables",
            "nombre_diagnostics_fg",
            "part_fg_pct",
        ],
    )


class GeoJSONJoinTests(unittest.TestCase):
    def write_geojson(self, features: list[dict], directory: str) -> Path:
        path = Path(directory) / "communes.geojson"
        path.write_text(
            json.dumps({"type": "FeatureCollection", "features": features}),
            encoding="utf-8",
        )
        return path

    def test_real_snapshot_joins_all_ademe_indicators_and_adds_map_fields(self):
        data = filter_dashboard_data(load_dashboard_data())
        commune_data = commune_indicators(data)
        joined, report = join_commune_indicators_to_geojson(commune_data, GEOJSON_PATH)

        self.assertEqual(report["nombre_communes_indicateurs"], 39)
        self.assertEqual(report["nombre_geometries"], 39)
        self.assertEqual(report["nombre_communes_associees"], 39)
        self.assertEqual(report["codes_ademe_sans_geometrie"], [])
        self.assertEqual(report["codes_geometries_sans_indicateur_ademe"], [])
        properties = joined["features"][0]["properties"]
        self.assertEqual(
            set(properties),
            {
                "code_insee",
                "nom_commune",
                "nombre_diagnostics",
                "nombre_diagnostics_exploitables",
                "nombre_diagnostics_fg",
                "part_fg_pct",
            },
        )
        self.assertIsInstance(properties["code_insee"], str)

    def test_reports_both_sides_of_unmatched_codes_without_approximate_join(self):
        values = indicators(
            [
                ("93001", "A", 12, 3, 25.0),
                ("93002", "B", 8, 2, 25.0),
            ]
        )
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_geojson([feature("93001"), feature("93003")], directory)
            joined, report = join_commune_indicators_to_geojson(values, path)

        self.assertEqual(report["nombre_communes_associees"], 1)
        self.assertEqual(report["codes_ademe_sans_geometrie"], ["93002"])
        self.assertEqual(report["codes_geometries_sans_indicateur_ademe"], ["93003"])
        unmatched = next(item for item in joined["features"] if item["properties"]["code_insee"] == "93003")
        self.assertIsNone(unmatched["properties"]["nombre_diagnostics_fg"])

    def test_applies_documented_93059_to_93066_mapping(self):
        values = indicators([("93059", "Saint-Denis", 4, 2, 50.0)])
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_geojson([feature("93066", "Saint-Denis")], directory)
            joined, report = join_commune_indicators_to_geojson(values, path)

        self.assertEqual(report["nombre_communes_associees"], 1)
        self.assertEqual(report["codes_harmonises_dans_jointure"], {"93059": "93066"})
        self.assertEqual(joined["features"][0]["properties"]["code_insee"], "93066")
        self.assertEqual(joined["features"][0]["properties"]["nombre_diagnostics_fg"], 2)

    def test_commune_name_is_optional_and_falls_back_to_geojson(self):
        values = pd.DataFrame(
            [("93001", 4, 4, 1, 25.0)],
            columns=[
                "code_insee",
                "nombre_diagnostics",
                "nombre_diagnostics_exploitables",
                "nombre_diagnostics_fg",
                "part_fg_pct",
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_geojson([feature("93001", "Nom officiel")], directory)
            joined, _ = join_commune_indicators_to_geojson(values, path)
        self.assertEqual(joined["features"][0]["properties"]["nom_commune"], "Nom officiel")

    def test_rejects_duplicate_keys_after_harmonization(self):
        values = indicators(
            [
                ("93059", "Saint-Denis", 4, 2, 50.0),
                ("93066", "Saint-Denis", 4, 2, 50.0),
            ]
        )
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_geojson([feature("93066")], directory)
            with self.assertRaisesRegex(ValueError, "dupliqué après harmonisation"):
                join_commune_indicators_to_geojson(values, path)

    def test_rejects_missing_or_malformed_insee_codes(self):
        values = indicators([(None, "A", 1, 0, 0.0)])
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_geojson([feature("93001")], directory)
            with self.assertRaisesRegex(ValueError, "absent ou non textuel"):
                join_commune_indicators_to_geojson(values, path)

            values = indicators([("9301", "A", 1, 0, 0.0)])
            with self.assertRaisesRegex(ValueError, "invalide"):
                join_commune_indicators_to_geojson(values, path)


if __name__ == "__main__":
    unittest.main()
