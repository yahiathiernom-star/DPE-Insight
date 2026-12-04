import json
import hashlib
import unittest
from pathlib import Path

from app.data import filter_dashboard_data, load_dashboard_data
from app.metrics import commune_indicators


ROOT = Path(__file__).resolve().parents[1]
GEOJSON_PATH = ROOT / "data" / "geo" / "communes_93.geojson"
MANIFEST_PATH = ROOT / "data" / "geo" / "communes_93_manifest.json"


class GeoJSONSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geojson = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_snapshot_contains_unique_string_codes_for_department_93(self):
        features = self.geojson["features"]
        codes = [feature["properties"]["code_insee"] for feature in features]
        departments = {
            feature["properties"]["code_insee_du_departement"]
            for feature in features
        }
        self.assertEqual(self.geojson["type"], "FeatureCollection")
        self.assertEqual(len(features), 39)
        self.assertEqual(len(codes), len(set(codes)))
        self.assertTrue(all(isinstance(code, str) for code in codes))
        self.assertEqual(departments, {"93"})
        self.assertEqual({feature["geometry"]["type"] for feature in features}, {"MultiPolygon"})

    def test_manifest_records_source_license_and_retrieval(self):
        self.assertEqual(self.manifest["feature_count"], 39)
        self.assertIn("Etalab", self.manifest["license"])
        self.assertEqual(self.manifest["commune_code_field"], "code_insee")
        self.assertTrue(self.manifest["retrieved_at_utc"].startswith("2026-12-04"))
        digest = hashlib.sha256(GEOJSON_PATH.read_bytes()).hexdigest()
        self.assertEqual(self.manifest["sha256"], digest)

    def test_snapshot_codes_cover_current_filtered_ademe_indicators(self):
        indicators = commune_indicators(
            filter_dashboard_data(load_dashboard_data())
        )
        indicator_codes = set(indicators["code_insee"])
        geometry_codes = {
            feature["properties"]["code_insee"]
            for feature in self.geojson["features"]
        }
        self.assertEqual(len(indicator_codes), 39)
        self.assertEqual(indicator_codes, geometry_codes)


if __name__ == "__main__":
    unittest.main()
