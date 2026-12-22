import unittest

import pandas as pd

from app.data import filter_dashboard_data, load_dashboard_data
from app.geography import join_commune_indicators_to_geojson
from app.map_visualization import (
    NO_DATA_VALUE,
    NO_CLASSIFIABLE_VALUE,
    build_commune_choropleth,
    selected_commune_code_from_event,
    selected_commune_details,
)
from app.metrics import commune_indicators


class CommuneMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_dashboard_data()

    def joined_for(self, data: pd.DataFrame) -> dict:
        indicators = commune_indicators(data)
        joined, _ = join_commune_indicators_to_geojson(indicators)
        return joined

    def test_map_contains_all_39_geojson_communes_and_hover_indicators(self):
        joined = self.joined_for(filter_dashboard_data(self.data))
        figure = build_commune_choropleth(joined)
        trace = figure.data[0]

        self.assertEqual(len(trace.locations), 39)
        self.assertEqual(len(set(trace.locations)), 39)
        self.assertEqual(trace.featureidkey, "properties.code_insee")
        self.assertIn("Diagnostics F/G", trace.hovertemplate)
        self.assertIn("Diagnostics classables A–G", trace.hovertemplate)
        self.assertIn("Part F/G", trace.hovertemplate)
        self.assertIn("Nombre de diagnostics F/G par commune", figure.layout.title.text)
        self.assertEqual(figure.layout.height, 500)

    def test_map_distinguishes_zero_no_data_and_no_classifiable_labels(self):
        joined = {
            "features": [
                {"properties": {"code_insee": "93001", "nom_commune": "A", "nombre_diagnostics": 2, "nombre_diagnostics_exploitables": 2, "nombre_diagnostics_fg": 0, "part_fg_pct": 0.0}},
                {"properties": {"code_insee": "93002", "nom_commune": "B", "nombre_diagnostics": None, "nombre_diagnostics_exploitables": None, "nombre_diagnostics_fg": None, "part_fg_pct": None}},
                {"properties": {"code_insee": "93003", "nom_commune": "C", "nombre_diagnostics": 3, "nombre_diagnostics_exploitables": 0, "nombre_diagnostics_fg": 0, "part_fg_pct": None}},
            ]
        }
        figure = build_commune_choropleth(joined)
        trace = figure.data[0]

        self.assertEqual(list(trace.z), [0, NO_DATA_VALUE, NO_CLASSIFIABLE_VALUE])
        self.assertIn("Diagnostics classables A–G", trace.hovertemplate)
        self.assertIn("Aucun DPE sous filtres", " ".join(a.text for a in figure.layout.annotations))
        self.assertIn("aucune classe A–G", " ".join(a.text for a in figure.layout.annotations))
        self.assertIn("0 diagnostic F/G", " ".join(a.text for a in figure.layout.annotations))

    def test_map_values_follow_active_year_and_building_type_filters(self):
        filtered = filter_dashboard_data(
            self.data,
            years=[2024],
            building_types=["maison"],
        )
        joined = self.joined_for(filtered)
        figure = build_commune_choropleth(joined)
        map_values = dict(zip(figure.data[0].locations, figure.data[0].z))
        expected = commune_indicators(filtered).set_index("code_insee")

        self.assertEqual(len(map_values), 39)
        for code, value in map_values.items():
            if code not in expected.index:
                self.assertEqual(value, NO_DATA_VALUE)
            else:
                self.assertEqual(value, expected.loc[code, "nombre_diagnostics_fg"])

    def test_empty_filtered_data_keeps_communes_and_marks_them_as_no_data(self):
        filtered = filter_dashboard_data(self.data, years=[], building_types=None)
        joined = self.joined_for(filtered)
        figure = build_commune_choropleth(joined)
        details = selected_commune_details(joined, "93001")

        self.assertEqual(len(figure.data[0].locations), 39)
        self.assertTrue(all(value == NO_DATA_VALUE for value in figure.data[0].z))
        self.assertIsNone(details["nombre_diagnostics_fg"])
        self.assertIsNone(details["nombre_diagnostics_exploitables"])
        self.assertEqual(details["nom_commune"], "Aubervilliers")

    def test_selected_commune_details_match_the_joined_indicator(self):
        joined = self.joined_for(filter_dashboard_data(self.data, years=[2024]))
        expected = commune_indicators(
            filter_dashboard_data(self.data, years=[2024])
        ).set_index("code_insee")
        code = "93001"
        details = selected_commune_details(joined, code)
        row = expected.loc[code]

        self.assertEqual(details["nombre_diagnostics_fg"], row["nombre_diagnostics_fg"])
        self.assertEqual(
            details["nombre_diagnostics_exploitables"],
            row["nombre_diagnostics_exploitables"],
        )
        self.assertEqual(details["part_fg_pct"], row["part_fg_pct"])

    def test_map_selection_event_resolves_by_location_or_customdata(self):
        by_location = {"selection": {"points": [{"location": "93001"}]}}
        by_customdata = {"selection": {"points": [{"customdata": ["93066", "Saint-Denis"]}]}}
        no_selection = {"selection": {"points": []}}

        self.assertEqual(selected_commune_code_from_event(by_location, ["93001"]), "93001")
        self.assertEqual(selected_commune_code_from_event(by_customdata, ["93066"]), "93066")
        self.assertIsNone(selected_commune_code_from_event(no_selection, ["93001"]))


if __name__ == "__main__":
    unittest.main()
