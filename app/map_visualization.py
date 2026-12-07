"""Plotly map helpers for the commune-level dashboard view."""

from collections.abc import Mapping

import plotly.graph_objects as go


NO_DATA_VALUE = -1
NO_DATA_COLOR = "#d9dee5"


def build_commune_choropleth(joined_geojson: dict, height: int = 500) -> go.Figure:
    """Build a responsive choropleth from already joined commune features."""
    features = joined_geojson.get("features", [])
    codes = []
    values = []
    hover = []

    for feature in features:
        props = feature["properties"]
        code = props["code_insee"]
        name = props.get("nom_commune") or code
        fg = props.get("nombre_diagnostics_fg")
        classifiable = props.get("nombre_diagnostics_exploitables")
        share = props.get("part_fg_pct")
        has_data = fg is not None and classifiable is not None

        codes.append(code)
        values.append(int(fg) if has_data else NO_DATA_VALUE)
        if not has_data:
            hover.append(
                [
                    code,
                    name,
                    "Aucune donnée sous les filtres",
                    "Aucune donnée sous les filtres",
                    "Indisponible",
                ]
            )
        else:
            share_label = "Indisponible (aucune classe A–G)" if share is None else f"{share:.2f} %"
            hover.append(
                [
                    code,
                    name,
                    f"{int(fg):,}".replace(",", " "),
                    f"{int(classifiable):,}".replace(",", " "),
                    share_label,
                ]
            )

    available_counts = [value for value in values if value >= 0]
    max_count = max(available_counts, default=0)
    zmax = max(1, max_count)
    zero_position = 1 / (zmax + 1)
    middle_position = zero_position + (1 - zero_position) * 0.55
    colorscale = [
        [0.0, NO_DATA_COLOR],
        [zero_position, "#fff7bc"],
        [middle_position, "#fdae61"],
        [1.0, "#b2182b"],
    ]

    if max_count:
        step = max(1, round(max_count / 4))
        ticks = list(range(0, max_count + 1, step))
        if ticks[-1] != max_count:
            ticks.append(max_count)
    else:
        ticks = [0]

    figure = go.Figure(
        go.Choropleth(
            geojson=joined_geojson,
            featureidkey="properties.code_insee",
            locations=codes,
            z=values,
            zmin=NO_DATA_VALUE,
            zmax=zmax,
            colorscale=colorscale,
            customdata=hover,
            colorbar={
                "title": {"text": "Diagnostics<br>F/G"},
                "tickmode": "array",
                "tickvals": [NO_DATA_VALUE, *ticks],
                "ticktext": ["Aucune donnée", *[str(tick) for tick in ticks]],
                "thickness": 15,
            },
            marker={"line": {"color": "white", "width": 0.7}},
            hovertemplate=(
                "<b>%{customdata[1]}</b> (%{location})<br>"
                "Diagnostics F/G : %{customdata[2]}<br>"
                "Diagnostics classables A–G : %{customdata[3]}<br>"
                "Part F/G parmi les classes A–G : %{customdata[4]}"
                "<extra></extra>"
            ),
        )
    )
    figure.update_geos(
        fitbounds="locations",
        visible=False,
        projection_type="mercator",
        showframe=False,
        bgcolor="rgba(0,0,0,0)",
    )
    figure.update_layout(
        height=height,
        title={
            "text": "Nombre de diagnostics F/G par commune",
            "x": 0.01,
            "xanchor": "left",
            "font": {"size": 16},
        },
        margin={"l": 0, "r": 0, "t": 42, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        uirevision="dpe93-communes",
    )
    return figure


def selected_commune_code_from_event(event: object, valid_codes: list[str]) -> str | None:
    """Extract one selected INSEE code from Streamlit's Plotly selection state."""
    selection = _event_value(event, "selection")
    points = _event_value(selection, "points") or []
    if not points:
        return None

    point = points[0]
    location = _event_value(point, "location")
    if location is not None and str(location) in valid_codes:
        return str(location)

    customdata = _event_value(point, "customdata")
    if isinstance(customdata, (list, tuple)) and customdata:
        code = str(customdata[0])
        if code in valid_codes:
            return code

    point_number = _event_value(point, "point_number")
    if isinstance(point_number, int) and 0 <= point_number < len(valid_codes):
        return valid_codes[point_number]
    return None


def selected_commune_details(joined_geojson: dict, code: str | None) -> dict | None:
    """Return the joined map properties for a selected commune, if present."""
    if code is None:
        return None
    for feature in joined_geojson.get("features", []):
        properties = feature.get("properties", {})
        if properties.get("code_insee") == code:
            return dict(properties)
    return None


def _event_value(event: object, key: str):
    if isinstance(event, Mapping):
        return event.get(key)
    return getattr(event, key, None)
