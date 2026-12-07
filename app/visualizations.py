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
    figure = px.bar(
        frame,
        x="part_fg_pct",
        y="periode_construction",
        orientation="h",
        text="label",
        custom_data=["nombre_diagnostics_exploitables", "nombre_diagnostics_fg"],
        title="Part des diagnostics F/G selon la période de construction",
        labels={
            "part_fg_pct": "Part F/G parmi les diagnostics classables A–G (%)",
            "periode_construction": "Période de construction",
        },
    )
    figure.update_traces(
        marker_color="#d96b3b",
        textposition="outside",
        hovertemplate=(
            "Période : %{y}<br>Part F/G : %{x:.2f} %<br>"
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
    """Build a 100% stacked A–G distribution with classifiable group sizes."""
    frame = distribution.copy()
    totals = frame[
        ["energie_chauffage", "nombre_diagnostics_exploitables"]
    ].drop_duplicates("energie_chauffage")
    sizes = totals.set_index("energie_chauffage")["nombre_diagnostics_exploitables"]
    frame["categorie_avec_effectif"] = frame["energie_chauffage"].map(
        lambda category: (
            f"{category} (n={int(sizes[category]):,})".replace(",", " ")
        )
    )
    category_order = frame["categorie_avec_effectif"].drop_duplicates().tolist()
    figure = px.bar(
        frame,
        x="part_pct",
        y="categorie_avec_effectif",
        color="classe",
        orientation="h",
        barmode="relative",
        category_orders={"classe": list("ABCDEFG"), "categorie_avec_effectif": category_order},
        color_discrete_map=ENERGY_CLASS_COLORS,
        custom_data=["nombre_diagnostics", "nombre_diagnostics_exploitables"],
        title="Répartition des classes énergétiques selon l’énergie de chauffage",
        labels={
            "part_pct": "Part des diagnostics classables A–G (%)",
            "categorie_avec_effectif": "Énergie principale de chauffage (n classable)"
        },
    )
    figure.update_traces(
        hovertemplate=(
            "Énergie : %{y}<br>Classe énergétique : %{fullData.name}<br>"
            "Diagnostics de cette classe : %{customdata[0]:,}<br>"
            "Diagnostics classables A–G dans la catégorie : %{customdata[1]:,}<br>"
            "Part dans la catégorie : %{x:.2f} %<extra></extra>"
        )
    )
    figure.update_layout(
        xaxis_title="Part de chaque classe parmi les diagnostics classables A–G (%)",
        yaxis_title="Énergie principale de chauffage",
        xaxis_range=[0, 100],
        xaxis_ticksuffix=" %",
        legend_title_text="Classe énergétique",
    )
    return figure


def build_housing_type_figure(indicators: pd.DataFrame):
    """Build F/G volume bars whose labels and hover show A–G shares and bases."""
    frame = indicators.sort_values(
        "nombre_diagnostics_fg", ascending=True, kind="stable"
    ).copy()
    frame["label"] = frame.apply(
        lambda row: (
            f"{int(row['nombre_diagnostics_fg']):,} F/G · "
            + (
                "part indisponible"
                if pd.isna(row["part_fg_pct"])
                else f"{row['part_fg_pct']:.1f} %"
            )
        ).replace(",", " "),
        axis=1,
    )
    figure = px.bar(
        frame,
        x="nombre_diagnostics_fg",
        y="type_batiment",
        orientation="h",
        text="label",
        custom_data=["nombre_diagnostics_exploitables", "part_fg_pct"],
        title="Diagnostics F/G par type de logement : volume et part",
        labels={
            "nombre_diagnostics_fg": "Nombre de diagnostics F/G",
            "type_batiment": "Type de logement",
        },
    )
    figure.update_traces(
        marker_color="#d96b3b",
        textposition="outside",
        hovertemplate=(
            "Type : %{y}<br>Diagnostics F/G : %{x:,}<br>"
            "Diagnostics classables A–G : %{customdata[0]:,}<br>"
            "Part F/G parmi les classes A–G : %{customdata[1]:.2f} %<extra></extra>"
        ),
    )
    figure.update_layout(
        xaxis_title="Nombre de diagnostics F/G",
        yaxis_title="Type de logement",
        margin={"r": 180},
        showlegend=False,
    )
    return figure
