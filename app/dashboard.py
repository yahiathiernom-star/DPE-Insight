"""Point d'entrée Streamlit du dashboard DPE Insight."""

import streamlit as st
import plotly.express as px
import pandas as pd

from app.data import (
    ALL_VALUES,
    DEFAULT_DATA_PATH,
    MISSING_VALUES,
    filter_dashboard_data,
    load_dashboard_data,
)
from app.metrics import (
    commune_indicators,
    energy_class_counts,
    monthly_diagnostic_counts,
    overview_metrics,
)


@st.cache_data(show_spinner="Chargement des diagnostics…")
def get_dashboard_data(path: str):
    """Cache les données par chemin de fichier."""
    return load_dashboard_data(path)


def main() -> None:
    st.set_page_config(page_title="DPE Insight", page_icon="🏠", layout="wide")
    st.title("DPE Insight")
    st.subheader("Seine-Saint-Denis (93)")
    st.caption(
        "Les données ADEME décrivent les diagnostics enregistrés et ne sont pas "
        "représentatives de l’ensemble du parc immobilier."
    )

    try:
        data = get_dashboard_data(str(DEFAULT_DATA_PATH))
    except FileNotFoundError as exc:
        st.error(f"{exc}. Préparez le fichier avec les étapes de téléchargement et de nettoyage du projet.")
        st.stop()
    except (ValueError, OSError) as exc:
        st.error(f"Erreur lors du chargement des données : {exc}")
        st.stop()

    st.sidebar.header("Filtres")
    years = sorted(data["annee_dpe"].dropna().astype(int).unique().tolist())
    year_options = [ALL_VALUES, *years]
    year_labels = {ALL_VALUES: "Toutes les années"}
    year_labels.update({year: str(year) for year in years})
    if data["annee_dpe"].isna().any():
        year_options.append(MISSING_VALUES)
        year_labels[MISSING_VALUES] = "Année manquante"
    selected_years = st.sidebar.multiselect(
        "Année du diagnostic",
        options=year_options,
        default=[ALL_VALUES],
        format_func=lambda value: year_labels[value],
    )

    selected_types = None
    has_building_type = "type_batiment" in data.columns
    if has_building_type:
        building_types = sorted(data["type_batiment"].dropna().unique().tolist())
        type_options = [ALL_VALUES, *building_types]
        type_labels = {ALL_VALUES: "Tous les types"}
        type_labels.update({value: value for value in building_types})
        if data["type_batiment"].isna().any():
            type_options.append(MISSING_VALUES)
            type_labels[MISSING_VALUES] = "Type manquant"
        selected_types = st.sidebar.multiselect(
            "Type de logement",
            options=type_options,
            default=[ALL_VALUES],
            format_func=lambda value: type_labels[value],
        )
    else:
        st.sidebar.info("Le type de logement n’est pas disponible dans les données.")

    filtered = filter_dashboard_data(
        data,
        years=selected_years,
        building_types=selected_types,
    )

    st.header("Vue d’ensemble")
    if filtered.empty:
        st.warning("Aucun diagnostic ne correspond aux filtres sélectionnés.")
    kpis = overview_metrics(filtered)
    columns = st.columns(4)
    columns[0].metric("Diagnostics DPE", f"{kpis['diagnostics']:,}".replace(",", " "))
    columns[1].metric("Diagnostics classés F ou G", f"{kpis['diagnostics_fg']:,}".replace(",", " "))
    share = "—" if kpis["part_fg_pct"] is None else f"{kpis['part_fg_pct']:.2f} %"
    columns[2].metric("Part F/G parmi les classes A à G renseignées", share)
    columns[3].metric("Communes couvertes", f"{kpis['communes']:,}".replace(",", " "))
    st.caption(
        "La part F/G concerne uniquement les diagnostics ADEME filtrés avec une classe A à G exploitable. "
        "Elle ne mesure pas la proportion de passoires dans le parc immobilier."
    )

    classes = energy_class_counts(filtered)
    class_figure = px.bar(
        classes,
        x="classe",
        y="nombre_diagnostics",
        category_orders={"classe": list("ABCDEFG")},
        title="Diagnostics par classe énergétique",
        labels={"classe": "Classe énergétique", "nombre_diagnostics": "Nombre de diagnostics"},
    )
    class_figure.update_layout(yaxis_title="Nombre de diagnostics", xaxis_title="Classe énergétique")
    st.plotly_chart(class_figure, width="stretch")
    st.caption("Source : ADEME, diagnostics de performance énergétique des logements existants, extraction locale du projet.")

    st.dataframe(filtered, width="stretch", hide_index=True)

    st.header("Évolution temporelle")
    monthly = monthly_diagnostic_counts(filtered)
    if monthly.empty:
        st.info("Aucune date de diagnostic exploitable pour tracer l’évolution mensuelle.")
    else:
        monthly_figure = px.line(
            monthly,
            x="mois",
            y="nombre_diagnostics",
            markers=True,
            title="Évolution mensuelle du nombre de diagnostics",
            labels={"mois": "Mois du diagnostic", "nombre_diagnostics": "Nombre de diagnostics"},
        )
        incomplete = monthly[monthly["mois_incomplet"]]
        if not incomplete.empty:
            monthly_figure.add_scatter(
                x=incomplete["mois"],
                y=incomplete["nombre_diagnostics"],
                mode="markers",
                marker={"color": "#d62728", "size": 10, "symbol": "diamond"},
                name="Mois incomplet",
                hovertemplate="%{x|%B %Y}<br>%{y} diagnostics<br>Mois incomplet<extra></extra>",
            )
            incomplete_months = ", ".join(incomplete["mois"].dt.strftime("%B %Y"))
            st.warning(f"Le graphique inclut le ou les mois incomplets signalés dans les données : {incomplete_months}.")
        monthly_figure.update_layout(yaxis_title="Nombre de diagnostics", xaxis_title="Mois du diagnostic")
        st.plotly_chart(monthly_figure, width="stretch")
    st.caption("Source : ADEME, diagnostics de performance énergétique des logements existants, extraction locale du projet.")

    st.header("Répartition territoriale")
    st.caption(
        "Les résultats portent sur des diagnostics ADEME enregistrés. "
        "Un diagnostic n’équivaut pas à un logement et ces résultats ne décrivent pas exhaustivement le parc immobilier."
    )
    territorial = commune_indicators(filtered)
    if territorial.empty:
        st.info("Aucun code INSEE communal exploitable ne correspond aux filtres sélectionnés.")
    else:
        st.caption(
            "Les diagnostics sans code INSEE valide du département 93 sont exclus de l’agrégation. "
            "Les dénominateurs ne comptent que les diagnostics classés de A à G. "
            "Le code 93059 est harmonisé vers 93066 selon la règle déjà utilisée pour l’intégration INSEE."
        )
        top_count = min(15, len(territorial))
        top = territorial.head(top_count).copy()
        top["libelle_commune"] = top.apply(
            lambda row: f"{row['commune']} ({row['code_insee']})"
            if pd.notna(row["commune"])
            else row["code_insee"],
            axis=1,
        )
        commune_figure = px.bar(
            top.sort_values("nombre_diagnostics_fg"),
            x="nombre_diagnostics_fg",
            y="libelle_commune",
            orientation="h",
            title=f"Top {top_count} communes par nombre de diagnostics F/G",
            labels={
                "nombre_diagnostics_fg": "Nombre de diagnostics F/G",
                "libelle_commune": "Commune (code INSEE)",
            },
            hover_data={
                "code_insee": True,
                "nombre_diagnostics_exploitables": True,
                "part_fg_pct": ":.2f",
                "libelle_commune": False,
            },
        )
        commune_figure.update_layout(
            xaxis_title="Nombre de diagnostics F/G",
            yaxis_title="Commune (code INSEE)",
        )
        st.plotly_chart(commune_figure, width="stretch")
        st.dataframe(
            territorial.rename(
                columns={
                    "code_insee": "Code INSEE",
                    "commune": "Commune",
                    "nombre_diagnostics_exploitables": "Diagnostics exploitables (A–G)",
                    "nombre_diagnostics_fg": "Diagnostics F/G",
                    "part_fg_pct": "Part F/G parmi les classes exploitables (%)",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    st.info(
        "Les contours communaux IGN sont préparés dans data/geo/communes_93.geojson et la jointure par code INSEE est validée. "
        "La carte interactive sera ajoutée dans une étape ultérieure. Source : IGN — ADMIN EXPRESS COG CARTO, Licence Ouverte Etalab 2.0."
    )

    st.header("Caractéristiques des logements")
    st.caption("Section réservée aux analyses des caractéristiques des logements.")


if __name__ == "__main__":
    main()
