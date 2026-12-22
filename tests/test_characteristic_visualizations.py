import unittest

import pandas as pd

from app.data import filter_dashboard_data
from app.metrics import (
    construction_period_indicators,
    heating_energy_label_distribution,
    housing_type_indicators,
)
from app.visualizations import (
    HOUSING_TYPE_COLORS,
    build_construction_period_figure,
    build_heating_energy_figure,
    build_housing_type_figure,
    build_housing_type_share_figure,
)


class CharacteristicVisualizationTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            {
                "periode_construction": ["avant 1948", "1948-1974", "1948-1974"],
                "energie_chauffage": ["Fioul", "Gaz naturel", "Gaz naturel"],
                "type_batiment": ["maison", "appartement", "appartement"],
                "etiquette_dpe": ["G", "F", "A"],
            }
        )

    def test_construction_chart_exposes_share_count_and_denominator(self):
        indicators = construction_period_indicators(self.data)
        figure = build_construction_period_figure(indicators)
        trace = figure.data[0]

        self.assertIn("diagnostics F/G", figure.layout.title.text)
        self.assertEqual(figure.layout.xaxis.title.text, "Part F/G parmi les diagnostics classables A–G (%)")
        self.assertTrue(any("n=2" in label for label in trace.text))
        self.assertIn("Diagnostics classables A–G", trace.hovertemplate)
        self.assertIn("Diagnostics F/G", trace.hovertemplate)

    def test_heating_chart_shows_all_label_classes_and_category_sizes(self):
        distribution = heating_energy_label_distribution(self.data)
        figure = build_heating_energy_figure(distribution)

        self.assertEqual(set(trace.name for trace in figure.data), set("ABCDEFG"))
        self.assertTrue(any("Gaz naturel (n=2)" in trace.y for trace in figure.data))
        self.assertIn("Diagnostics classables A–G dans la catégorie", figure.data[0].hovertemplate)
        self.assertEqual(list(figure.layout.xaxis.range), [0, 100])

    def test_heating_categories_are_ordered_from_highest_to_lowest_fg_share(self):
        data = pd.DataFrame(
            {
                "energie_chauffage": ["Fioul", "Gaz naturel", "Gaz naturel"],
                "etiquette_dpe": ["G", "F", "A"],
            }
        )
        figure = build_heating_energy_figure(heating_energy_label_distribution(data))

        # Plotly reverses the y category array for horizontal bars; with the
        # reversed axis this puts Fioul (100%) above Gaz naturel (50%).
        self.assertEqual(
            list(figure.layout.yaxis.categoryarray),
            ["Gaz naturel (n=2)", "Fioul (n=1)"],
        )
        self.assertEqual(figure.layout.yaxis.autorange, "reversed")

    def test_heating_chart_hides_other_and_unspecified_categories(self):
        data = pd.DataFrame(
            {
                "energie_chauffage": ["Gaz naturel", "Autre", "Non renseigné"],
                "etiquette_dpe": ["A", "F", "G"],
            }
        )
        figure = build_heating_energy_figure(heating_energy_label_distribution(data))

        categories = {category for trace in figure.data for category in trace.y}
        self.assertEqual(categories, {"Gaz naturel (n=1)"})

    def test_housing_type_chart_displays_fg_volume_share_and_base(self):
        indicators = housing_type_indicators(self.data)
        figure = build_housing_type_figure(indicators)
        trace = figure.data[0]

        self.assertEqual(figure.layout.xaxis.title.text, "Nombre de diagnostics classés F ou G")
        self.assertIn("F/G", " ".join(trace.text))
        self.assertIn("Diagnostics classables A–G", trace.hovertemplate)

    def test_housing_type_share_chart_uses_classifiable_base(self):
        indicators = housing_type_indicators(self.data)
        figure = build_housing_type_share_figure(indicators)
        trace = figure.data[0]

        self.assertEqual(
            figure.layout.xaxis.title.text,
            "Part des diagnostics classés F ou G parmi les diagnostics classables A–G (%)",
        )
        self.assertIn("n A–G=", " ".join(trace.text))
        self.assertIn("Diagnostics classables A–G", trace.hovertemplate)

    def test_housing_type_colors_match_across_volume_and_share_charts(self):
        indicators = housing_type_indicators(self.data)
        volume = build_housing_type_figure(indicators)
        share = build_housing_type_share_figure(indicators)

        for type_name, expected_color in HOUSING_TYPE_COLORS.items():
            volume_trace = next(trace for trace in volume.data if trace.name == type_name)
            share_trace = next(trace for trace in share.data if trace.name == type_name)
            self.assertEqual(volume_trace.marker.color, expected_color)
            self.assertEqual(share_trace.marker.color, expected_color)

    def test_characteristic_indicators_follow_the_same_global_filters(self):
        data = pd.DataFrame(
            {
                "annee_dpe": [2023, 2024, 2024, 2024],
                "type_batiment": ["maison", "maison", "appartement", "maison"],
                "periode_construction": ["avant 1948", "1948-1974", "avant 1948", "1948-1974"],
                "energie_chauffage": ["Fioul", "Gaz naturel", "Fioul", "Gaz naturel"],
                "etiquette_dpe": ["G", "F", "A", "A"],
            }
        )
        filtered = filter_dashboard_data(
            data, years=[2024], building_types=["maison"]
        )
        periods = construction_period_indicators(filtered).set_index("periode_construction")
        building = build_housing_type_figure(housing_type_indicators(filtered))
        heating = heating_energy_label_distribution(filtered)

        self.assertEqual(periods.loc["1948-1974", "nombre_diagnostics_exploitables"], 2)
        self.assertNotIn("avant 1948", periods.index)
        self.assertEqual(set(heating["energie_chauffage"]), {"Gaz naturel"})
        self.assertEqual(list(building.data[0].y), ["maison"])


if __name__ == "__main__":
    unittest.main()
