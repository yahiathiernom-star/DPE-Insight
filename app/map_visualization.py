"""Plotly map helpers for the commune-level dashboard view."""

from collections.abc import Mapping

import plotly.graph_objects as go


NO_DATA_VALUE = -2
NO_CLASSIFIABLE_VALUE = -1
NO_DATA_COLOR = "#d9d9cf"
NO_CLASSIFIABLE_COLOR = "#b9b7ac"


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
        total = props.get("nombre_diagnostics")
        share = props.get("part_fg_pct")

        codes.append(code)
        if total is None:
            values.append(NO_DATA_VALUE)
            hover.append(
                [
                    code,
                    name,
                    "Aucune donnée sous les filtres",
                    "Aucune donnée sous les filtres",
                    "Indisponible",
                ]
            )
        elif classifiable == 0:
            values.append(NO_CLASSIFIABLE_VALUE)
            hover.append(
                [code, name, "0", "0", "Indisponible (aucune classe A–G exploitable)"]
            )
        else:
            values.append(int(fg))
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
    no_classifiable_position = 1 / (zmax + 2)
    zero_position = 2 / (zmax + 2)
    middle_position = zero_position + (1 - zero_position) * 0.55
    colorscale = [
        [0.0, NO_DATA_COLOR],
        [no_classifiable_position, NO_CLASSIFIABLE_COLOR],
        [zero_position, "#f0c4b5"],
        [middle_position, "#df8069"],
        [1.0, "#9f382b"],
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
                "tickmode": "array",
                "tickvals": ticks,
                "ticktext": [str(tick) for tick in ticks],
                "thickness": 13,
                "len": 0.68,
                "y": 0.58,
                "yanchor": "middle",
                "x": 1.015,
                "xanchor": "left",
                "tickfont": {"color": "#282b27", "size": 10},
                "title": {"text": "DPE F/G", "font": {"color": "#282b27", "size": 11}},
            },
            marker={"line": {"color": "#fbfaf6", "width": 1}},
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
        lataxis={"range": [48.82, 49.03]},
        lonaxis={"range": [2.28, 2.67]},
        showframe=False,
        bgcolor="rgba(0,0,0,0)",
    )
    figure.update_layout(
        height=height,
        title="Nombre de diagnostics F/G par commune",
        margin={"l": 0, "r": 180, "t": 32, "b": 55},
        font={"family": "Arial, Helvetica, sans-serif", "color": "#282b27", "size": 13},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        uirevision="dpe93-communes",
        annotations=[
            {
                "x": 1.015, "y": 0.22, "xref": "paper", "yref": "paper",
                "text": f"<span style='color:{NO_DATA_COLOR}'>■</span> Aucun DPE sous filtres",
                "showarrow": False, "xanchor": "left", "yanchor": "middle",
                "font": {"family": "Arial, Helvetica, sans-serif", "size": 9, "color": "#282b27"},
            },
            {
                "x": 1.015, "y": 0.14, "xref": "paper", "yref": "paper",
                "text": f"<span style='color:{NO_CLASSIFIABLE_COLOR}'>■</span> DPE présents, aucune classe A–G",
                "showarrow": False, "xanchor": "left", "yanchor": "middle",
                "font": {"family": "Arial, Helvetica, sans-serif", "size": 9, "color": "#282b27"},
            },
            {
                "x": 1.015, "y": 0.06, "xref": "paper", "yref": "paper",
                "text": "<span style='color:#f0c4b5'>■</span> 0 diagnostic F/G parmi les A–G",
                "showarrow": False, "xanchor": "left", "yanchor": "middle",
                "font": {"family": "Arial, Helvetica, sans-serif", "size": 9, "color": "#282b27"},
            },
        ],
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
