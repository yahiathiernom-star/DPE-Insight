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
    construction_period_indicators,
    energy_class_counts,
    heating_energy_label_distribution,
    housing_type_indicators,
    monthly_diagnostic_counts,
    overview_metrics,
)
from app.geography import join_commune_indicators_to_geojson
from app.map_visualization import (
    build_commune_choropleth,
    selected_commune_code_from_event,
    selected_commune_details,
)
from app.visualizations import (
    build_construction_period_figure,
    build_heating_energy_figure,
    build_housing_type_figure,
)


@st.cache_data(show_spinner="Chargement des diagnostics…")
def get_dashboard_data(path: str):
    """Cache les données par chemin de fichier."""
    return load_dashboard_data(path)


def _reset_commune_map_selection() -> None:
    st.session_state["territorial_selected_code"] = None
    st.session_state["territorial_map_revision"] += 1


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

    st.header("A. Vue d’ensemble — quelle est l’ampleur des diagnostics F/G ?")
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

    with st.expander("Explorer les diagnostics individuels"):
        st.caption(
            "Lignes ADEME après filtres globaux. Il s’agit de diagnostics, pas d’un inventaire des logements."
        )
        st.dataframe(filtered, width="stretch", hide_index=True)

    st.header("B. Évolution temporelle — combien de diagnostics sont enregistrés ?")
    monthly = monthly_diagnostic_counts(filtered)
    if monthly.empty:
        st.info("Aucune date de diagnostic exploitable pour tracer l’évolution mensuelle.")
    else:
        monthly_figure = px.line(
            monthly,
            x="mois",
            y="nombre_diagnostics",
            markers=True,
            title="Nombre mensuel de diagnostics DPE enregistrés",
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
        monthly_figure.update_layout(
            yaxis_title="Nombre de diagnostics ADEME datés",
            xaxis_title="Mois d’établissement du diagnostic",
        )
        st.plotly_chart(monthly_figure, width="stretch")
        missing_dates = int(filtered["date_etablissement_dpe"].isna().sum())
        st.caption(
            f"Diagnostics sans date exploitable exclus de la série : {missing_dates:,}. "
            "Le volume de diagnostics enregistrés ne mesure pas l’évolution du parc immobilier."
            .replace(",", " ")
        )
    st.caption("Source : ADEME, diagnostics de performance énergétique des logements existants, extraction locale du projet.")

    st.header("C. Répartition territoriale — où sont enregistrés les diagnostics F/G ?")
    st.caption(
        "Les résultats portent sur des diagnostics ADEME enregistrés. "
        "Un diagnostic n’équivaut pas à un logement et ces résultats ne décrivent pas exhaustivement le parc immobilier."
    )
    territorial = commune_indicators(filtered)
    if not territorial.empty:
        st.caption(
            "Les diagnostics sans code INSEE valide du département 93 sont exclus de l’agrégation. "
            "Les dénominateurs ne comptent que les diagnostics classés de A à G. "
            "Le code 93059 est harmonisé vers 93066 selon la règle déjà utilisée pour l’intégration INSEE."
        )

    joined_map, map_report = join_commune_indicators_to_geojson(territorial)
    unmatched_ademe = map_report["codes_ademe_sans_geometrie"]
    unmatched_geometry = map_report["codes_geometries_sans_indicateur_ademe"]
    if unmatched_ademe or unmatched_geometry:
        st.warning(
            "La jointure cartographique n’est pas complète. "
            f"Codes ADEME sans géométrie : {', '.join(unmatched_ademe) or 'aucun'} ; "
            f"géométries sans indicateur ADEME : {', '.join(unmatched_geometry) or 'aucune'}."
        )
    valid_map_codes = [
        feature["properties"]["code_insee"] for feature in joined_map["features"]
    ]
    if "territorial_selected_code" not in st.session_state:
        st.session_state["territorial_selected_code"] = None
    if "territorial_map_revision" not in st.session_state:
        st.session_state["territorial_map_revision"] = 0
    map_key = f"territorial_commune_map_{st.session_state['territorial_map_revision']}"

    def capture_commune_map_selection() -> None:
        event = st.session_state.get(map_key)
        st.session_state["territorial_selected_code"] = selected_commune_code_from_event(
            event, valid_map_codes
        )

    commune_map = build_commune_choropleth(joined_map)
    st.plotly_chart(
        commune_map,
        width="stretch",
        key=map_key,
        on_select=capture_commune_map_selection,
        selection_mode="points",
        config={"scrollZoom": False, "displaylogo": False},
        alt="Carte choroplèthe des 39 communes, colorées selon le nombre de diagnostics DPE F/G.",
    )

    selector_column, reset_column = st.columns([5, 1])
    selected_code = selector_column.selectbox(
        "Commune à consulter",
        options=[None, *valid_map_codes],
        format_func=lambda code: (
            "Vue d’ensemble — aucune commune sélectionnée"
            if code is None
            else next(
                (
                    f"{feature['properties'].get('nom_commune') or code} ({code})"
                    for feature in joined_map["features"]
                    if feature["properties"]["code_insee"] == code
                ),
                code,
            )
        ),
        key="territorial_selected_code",
    )
    reset_column.button(
        "Réinitialiser",
        key="territorial_reset_map_selection",
        on_click=_reset_commune_map_selection,
        help="Effacer la commune sélectionnée et revenir à la vue d’ensemble.",
        width="stretch",
    )

    selected_details = selected_commune_details(joined_map, selected_code)
    if selected_details is not None:
        name = selected_details.get("nom_commune") or selected_code
        st.subheader(f"{name} — {selected_code}")
        if selected_details["nombre_diagnostics_exploitables"] is None:
            st.info("Aucun diagnostic ADEME ne correspond aux filtres actifs pour cette commune.")
        else:
            detail_columns = st.columns(3)
            detail_columns[0].metric(
                "Diagnostics classés F/G",
                f"{selected_details['nombre_diagnostics_fg']:,}".replace(",", " "),
            )
            detail_columns[1].metric(
                "Diagnostics classables (A–G)",
                f"{selected_details['nombre_diagnostics_exploitables']:,}".replace(",", " "),
            )
            selected_share = selected_details["part_fg_pct"]
            detail_columns[2].metric(
                "Part F/G parmi les classes A–G",
                "Indisponible" if selected_share is None else f"{selected_share:.2f} %",
            )

    if territorial.empty:
        st.info("Aucun diagnostic avec un code INSEE communal exploitable ne correspond aux filtres sélectionnés.")
    else:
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
    commune_table = pd.DataFrame(
        [feature["properties"] for feature in joined_map["features"]]
    ).rename(
        columns={
            "code_insee": "Code INSEE",
            "nom_commune": "Commune",
            "nombre_diagnostics_exploitables": "Diagnostics classables A–G",
            "nombre_diagnostics_fg": "Diagnostics F/G",
            "part_fg_pct": "Part F/G parmi les classes A–G (%)",
        }
    )
    with st.expander("Consulter le tableau exhaustif des 39 communes"):
        st.dataframe(commune_table, width="stretch", hide_index=True)

    st.info(
        "Couleurs : nombre de diagnostics F/G. Les communes grisées n’ont aucun diagnostic dans le sous-ensemble filtré. "
        "Les comptes portent sur des diagnostics, pas sur des logements uniques. Source des contours : IGN — ADMIN EXPRESS COG CARTO, Licence Ouverte Etalab 2.0."
    )

    st.header("D. Caractéristiques — quels profils de diagnostics sont associés aux classes F/G ?")
    st.caption(
        "Les comparaisons sont descriptives et ne démontrent pas de lien de causalité. "
        "Les dénominateurs sont les diagnostics classables A–G, pas le parc de logements."
    )

    construction = construction_period_indicators(filtered)
    st.subheader("Période de construction")
    st.caption(
        "Part F/G par période ; le nombre de diagnostics classables A–G est indiqué dans chaque barre. "
        "Les périodes détaillées suivent les catégories ADEME du nettoyage du projet."
    )
    if construction.empty:
        st.info("Aucun diagnostic ne correspond aux filtres actifs.")
    else:
        construction_figure = build_construction_period_figure(construction)
        st.plotly_chart(construction_figure, width="stretch")
        st.caption("Source : ADEME, diagnostics DPE nettoyés ; période de construction déclarée dans le diagnostic.")

    heating = heating_energy_label_distribution(filtered)
    st.subheader("Énergie principale de chauffage")
    st.caption(
        "Chaque barre est répartie à 100 % entre les classes A–G au sein de sa catégorie. "
        "L’effectif classable de chaque catégorie figure dans son libellé et au survol. "
        "La catégorie Électricité ne distingue pas chauffage électrique direct et pompe à chaleur. "
        "L’association observée ne permet pas de conclure à un effet causal du chauffage."
    )
    if heating.empty:
        st.info("Aucune classe énergétique exploitable ne correspond aux filtres actifs.")
    else:
        heating_figure = build_heating_energy_figure(heating)
        st.plotly_chart(heating_figure, width="stretch")
        st.caption("Source : ADEME ; énergie principale de chauffage regroupée selon les catégories documentées du projet.")

    building = housing_type_indicators(filtered)
    st.subheader("Type de logement")
    st.caption(
        "Les barres comparent le nombre de diagnostics F/G ; les étiquettes donnent aussi leur part parmi les diagnostics classables A–G. "
        "Le nombre classable, dénominateur de cette part, est disponible au survol."
    )
    if building.empty:
        st.info("Aucun diagnostic ne correspond aux filtres actifs.")
    else:
        building_figure = build_housing_type_figure(building)
        st.plotly_chart(building_figure, width="stretch")
        st.caption("Source : ADEME, diagnostics de performance énergétique des logements existants, extraction locale du projet.")


if __name__ == "__main__":
    main()
