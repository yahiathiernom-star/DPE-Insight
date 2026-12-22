"""Plotly figures for housing-characteristic analyses."""

import pandas as pd
import plotly.express as px


ENERGY_CLASS_COLORS = {
    "A": "#168a45",
    "B": "#55a84f",
    "C": "#a4bf42",
    "D": "#f2d13d",
    "E": "#f2a13a",
    "F": "#e76a32",
    "G": "#c93632",
}
HOUSING_TYPE_COLORS = {
    "maison": "#c85f48",
    "appartement": "#727a50",
}


def _format_percentage(value: object) -> str:
    """Display an unavailable share explicitly instead of exposing NaN."""
    if pd.isna(value):
        return "Indisponible"
    return f"{float(value):.2f} %"


def build_construction_period_figure(indicators: pd.DataFrame):
    """Build a period comparison with F/G shares and visible A–G sample sizes."""
    frame = indicators.copy()
    frame["part_label"] = frame["part_fg_pct"].map(
        lambda value: "Part indisponible"
        if pd.isna(value)
        else f"{value:.1f} %"
    )
    frame["label"] = frame.apply(
        lambda row: (
            f"{row['part_label']} · n={int(row['nombre_diagnostics_exploitables']):,}"
            .replace(",", " ")
        ),
        axis=1,
    )
    frame["part_value_label"] = frame["part_fg_pct"].map(_format_percentage)
    figure = px.bar(
        frame,
        x="part_fg_pct",
        y="periode_construction",
        orientation="h",
        text="label",
        custom_data=[
            "nombre_diagnostics_exploitables",
            "nombre_diagnostics_fg",
            "part_value_label",
        ],
        title="Part des diagnostics F/G selon la période de construction",
        labels={
            "part_fg_pct": "Part F/G parmi les diagnostics classables A–G (%)",
            "periode_construction": "Période de construction",
        },
    )
    figure.update_traces(
        marker_color="#e77962",
        textposition="outside",
        textfont={"color": "#282b27", "size": 13},
        cliponaxis=False,
        hovertemplate=(
            "Période : %{y}<br>Part F/G : %{customdata[2]}<br>"
            "Diagnostics classables A–G : %{customdata[0]:,}<br>"
            "Diagnostics F/G : %{customdata[1]:,}<extra></extra>"
        ),
    )
    figure.update_layout(
        xaxis_title="Part F/G parmi les diagnostics classables A–G (%)",
        yaxis_title="Période de construction",
        xaxis_ticksuffix=" %",
        margin={"r": 150},
        showlegend=False,
    )
    return figure


def build_heating_energy_figure(distribution: pd.DataFrame):
    """Build a 100% A–G chart, excluding unspecified and catch-all energies."""
    frame = distribution.loc[
        ~distribution["energie_chauffage"].isin(["Autre", "Non renseigné"])
    ].copy()
    if frame.empty:
        return px.bar(title="Répartition des classes énergétiques selon l’énergie de chauffage")
    totals = frame[
        ["energie_chauffage", "nombre_diagnostics_exploitables"]
    ].drop_duplicates("energie_chauffage")
    sizes = totals.set_index("energie_chauffage")["nombre_diagnostics_exploitables"]
    frame["categorie_avec_effectif"] = frame["energie_chauffage"].map(
        lambda category: (
            f"{category} (n={int(sizes[category]):,})".replace(",", " ")
        )
    )
    # Plotly Express creates a trace for every A–G class, including classes
    # absent from a category. Keep those zero-width segments unlabeled instead
    # of formatting their missing share as the literal string "nan".
    frame["part_label"] = frame["part_pct"].map(
        lambda value: f"{value:.0f}%" if pd.notna(value) and value > 0 else None
    )
    category_stats = totals.copy()
    category_stats["nombre_diagnostics_fg"] = (
        frame.loc[frame["classe"].isin(["F", "G"])]
        .groupby("energie_chauffage")["nombre_diagnostics"]
        .sum()
        .reindex(category_stats["energie_chauffage"], fill_value=0)
        .to_numpy()
    )
    category_stats["part_fg_pct"] = (
        category_stats["nombre_diagnostics_fg"]
        .div(category_stats["nombre_diagnostics_exploitables"].replace(0, float("nan")))
        .mul(100)
    )
    category_stats["categorie_avec_effectif"] = category_stats["energie_chauffage"].map(
        lambda category: f"{category} (n={int(sizes[category]):,})".replace(",", " ")
    )
    category_order = category_stats.sort_values(
        ["part_fg_pct", "nombre_diagnostics_exploitables", "energie_chauffage"],
        ascending=[False, False, True], na_position="last", kind="stable",
    )["categorie_avec_effectif"].tolist()
    figure = px.bar(
        frame,
        x="part_pct",
        y="categorie_avec_effectif",
        color="classe",
        orientation="h",
        barmode="relative",
        category_orders={"classe": list("ABCDEFG"), "categorie_avec_effectif": category_order},
        color_discrete_map=ENERGY_CLASS_COLORS,
        text="part_label",
        custom_data=["nombre_diagnostics", "nombre_diagnostics_exploitables"],
        title="Répartition des classes énergétiques selon l’énergie de chauffage",
        labels={
            "part_pct": "Part des diagnostics classables A–G (%)",
            "categorie_avec_effectif": "Énergie principale de chauffage (n classable)"
        },
    )
    figure.update_traces(
        textposition="auto",
        textfont={"size": 11},
        insidetextanchor="middle",
        hovertemplate=(
            "Énergie : %{y}<br>Classe énergétique : %{fullData.name}<br>"
            "Diagnostics de cette classe : %{customdata[0]:,}<br>"
            "Diagnostics classables A–G dans la catégorie : %{customdata[1]:,}<br>"
            "Part dans la catégorie : %{x:.2f} %<extra></extra>"
        )
    )
    for trace in figure.data:
        trace.textfont = {"color": "#ffffff" if trace.name in {"F", "G"} else "#282b27", "size": 11}
    figure.update_layout(
        xaxis_title="Part de chaque classe parmi les diagnostics classables A–G (%)",
        yaxis_title="Énergie principale de chauffage",
        xaxis_range=[0, 100],
        xaxis_ticksuffix=" %",
        legend_title_text="Classe énergétique",
    )
    figure.update_yaxes(autorange="reversed")
    return figure


def build_housing_type_figure(indicators: pd.DataFrame):
    """Build F/G count bars with classifiable bases in the hover."""
    frame = indicators.sort_values(
        "nombre_diagnostics_fg", ascending=True, kind="stable"
    ).copy()
    frame["label"] = frame.apply(
        lambda row: (
            f"{int(row['nombre_diagnostics_fg']):,} DPE F/G · n A–G={int(row['nombre_diagnostics_exploitables']):,}"
        ).replace(",", " "),
        axis=1,
    )
    frame["part_label"] = frame["part_fg_pct"].map(_format_percentage)
    figure = px.bar(
        frame,
        x="nombre_diagnostics_fg",
        y="type_batiment",
        color="type_batiment",
        orientation="h",
        text="label",
        custom_data=["nombre_diagnostics_exploitables", "part_label"],
        color_discrete_map=HOUSING_TYPE_COLORS,
        title=None,
        labels={
            "nombre_diagnostics_fg": "Nombre de diagnostics classés F ou G",
            "type_batiment": "Type de logement",
        },
    )
    figure.update_traces(
        textposition="outside",
        textfont={"color": "#282b27", "size": 13},
        cliponaxis=False,
        hovertemplate=(
            "Type : %{y}<br>Diagnostics F/G : %{x:,}<br>"
            "Diagnostics classables A–G : %{customdata[0]:,}<br>"
            "Part F/G parmi les classes A–G : %{customdata[1]}<extra></extra>"
        ),
    )
    figure.update_layout(
        xaxis_title="Nombre de diagnostics classés F ou G",
        yaxis_title="Type de logement",
        margin={"r": 180},
        legend_title_text="Type",
    )
    return figure


def build_housing_type_share_figure(indicators: pd.DataFrame):
    """Build a separate F/G share chart, retaining classifiable sample sizes."""
    frame = indicators.sort_values("part_fg_pct", ascending=True, kind="stable").copy()
    frame["label"] = frame["nombre_diagnostics_exploitables"].map(
        lambda value: f"n A–G={int(value):,}".replace(",", " ")
    )
    frame["part_label"] = frame["part_fg_pct"].map(_format_percentage)
    figure = px.bar(
        frame,
        x="part_fg_pct",
        y="type_batiment",
        color="type_batiment",
        orientation="h",
        text="label",
        custom_data=["nombre_diagnostics_exploitables", "nombre_diagnostics_fg", "part_label"],
        color_discrete_map=HOUSING_TYPE_COLORS,
        title=None,
        labels={
            "part_fg_pct": "Part des diagnostics classés F ou G (%)",
            "type_batiment": "Type ADEME",
        },
    )
    figure.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Type : %{y}<br>Part F/G : %{customdata[2]}<br>"
            "Diagnostics classables A–G : %{customdata[0]:,}<br>"
            "Diagnostics F/G : %{customdata[1]:,}<extra></extra>"
        ),
    )
    figure.update_layout(
        xaxis_title="Part des diagnostics classés F ou G parmi les diagnostics classables A–G (%)",
        yaxis_title="Type ADEME",
        xaxis_ticksuffix=" %",
        margin={"r": 125},
        legend_title_text="Type",
    )
    return figure
