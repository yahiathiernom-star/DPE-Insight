"""One-screen Streamlit dashboard for DPE Insight."""

import pandas as pd
import plotly.express as px
import streamlit as st

from app.data import (
    ALL_VALUES,
    DEFAULT_DATA_PATH,
    MISSING_VALUES,
    filter_dashboard_data,
    load_dashboard_data,
)
from app.geography import join_commune_indicators_to_geojson
from app.map_visualization import (
    build_commune_choropleth,
    selected_commune_code_from_event,
    selected_commune_details,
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
from app.visualizations import (
    build_construction_period_figure,
    build_heating_energy_figure,
    build_housing_type_figure,
)


@st.cache_data(show_spinner="Chargement des diagnostics…")
def get_dashboard_data(path: str) -> pd.DataFrame:
    """Cache les données par chemin de fichier."""
    return load_dashboard_data(path)


def _format_count(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def _reset_commune_map_selection() -> None:
    st.session_state["territorial_selected_code"] = None
    st.session_state["territorial_map_revision"] += 1


def _render_header(data: pd.DataFrame) -> None:
    first, last = data["date_etablissement_dpe"].min(), data["date_etablissement_dpe"].max()
    period = "Période ADEME indisponible"
    if pd.notna(first) and pd.notna(last):
        period = f"DPE établis de {first:%m/%Y} à {last:%m/%Y}"

    title_column, period_column = st.columns([4, 1])
    title_column.markdown("# DPE 93 · Seine-Saint-Denis")
    title_column.caption("Où sont enregistrés les diagnostics énergétiques F/G ?")
    period_column.markdown(f"<div class='period-label'>{period}</div>", unsafe_allow_html=True)


def _render_filters(data: pd.DataFrame) -> tuple[list, list | None]:
    st.sidebar.header("Filtres globaux")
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
    if "type_batiment" in data.columns:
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
    return selected_years, selected_types


def _render_overview(filtered: pd.DataFrame, joined_map: dict, valid_codes: list[str], map_key: str) -> None:
    metrics = overview_metrics(filtered)
    classes = energy_class_counts(filtered)

    metric_column, fg_column, classes_column = st.columns([1, 1, 1.35], gap="small")
    with metric_column.container(border=True):
        st.metric("Diagnostics analysés", _format_count(metrics["diagnostics"]))
        st.caption(f"{metrics['communes']} communes couvertes après harmonisation")
    with fg_column.container(border=True):
        st.metric("Diagnostics classés F/G", _format_count(metrics["diagnostics_fg"]))
        share = "Indisponible" if metrics["part_fg_pct"] is None else f"{metrics['part_fg_pct']:.2f} %"
        st.caption(f"{share} des diagnostics avec une classe A–G")
    with classes_column.container(border=True):
        st.markdown("**Répartition des classes A–G**")
        class_figure = px.bar(
            classes,
            x="classe",
            y="nombre_diagnostics",
            category_orders={"classe": list("ABCDEFG")},
            color="classe",
            color_discrete_map={
                "A": "#168a45", "B": "#55a84f", "C": "#a4bf42",
                "D": "#f2d13d", "E": "#f2a13a", "F": "#e76a32", "G": "#c93632",
            },
            labels={"classe": "Classe", "nombre_diagnostics": "Diagnostics"},
        )
        class_figure.update_layout(
            height=135,
            margin={"l": 5, "r": 5, "t": 0, "b": 5},
            xaxis_title=None,
            yaxis_title=None,
            showlegend=False,
            font={"size": 10},
        )
        class_figure.update_yaxes(tickformat="~s", nticks=3)
        st.plotly_chart(class_figure, width="stretch", height=135, config={"displayModeBar": False})

    map_column, ranking_column = st.columns([1.15, 1], gap="medium")

    def capture_commune_selection() -> None:
        st.session_state["territorial_selected_code"] = selected_commune_code_from_event(
            st.session_state.get(map_key), valid_codes
        )

    with map_column:
        st.plotly_chart(
            build_commune_choropleth(joined_map, height=330),
            width="stretch",
            height=330,
            key=map_key,
            on_select=capture_commune_selection,
            selection_mode="points",
            config={"scrollZoom": False, "displaylogo": False, "displayModeBar": False},
            alt="Carte des 39 communes, colorées selon le nombre de diagnostics DPE F/G.",
        )
    with ranking_column:
        territorial = commune_indicators(filtered)
        if territorial.empty:
            st.info("Aucun diagnostic communal ne correspond aux filtres sélectionnés.")
        else:
            top = territorial.head(15).copy()
            top["libelle_commune"] = top.apply(
                lambda row: f"{row['commune']} ({row['code_insee']})"
                if pd.notna(row["commune"])
                else row["code_insee"],
                axis=1,
            )
            figure = px.bar(
                top.sort_values("nombre_diagnostics_fg"),
                x="nombre_diagnostics_fg",
                y="libelle_commune",
                orientation="h",
                title="Top 15 communes · diagnostics F/G",
                labels={
                    "nombre_diagnostics_fg": "Diagnostics F/G",
                    "libelle_commune": "Commune (code INSEE)",
                },
                hover_data={
                    "code_insee": True,
                    "nombre_diagnostics_exploitables": True,
                    "part_fg_pct": ":.2f",
                    "libelle_commune": False,
                },
            )
            figure.update_layout(
                height=330,
                margin={"l": 4, "r": 8, "t": 45, "b": 8},
                xaxis_title="Nombre de diagnostics F/G",
                yaxis_title=None,
                font={"size": 10},
            )
            st.plotly_chart(
                figure,
                width="stretch",
                height=330,
                config={"displayModeBar": False},
            )


def _render_temporal_analysis(filtered: pd.DataFrame) -> None:
    monthly = monthly_diagnostic_counts(filtered)
    if monthly.empty:
        st.info("Aucune date de diagnostic exploitable pour tracer l’évolution mensuelle.")
        return

    figure = px.line(
        monthly,
        x="mois",
        y="nombre_diagnostics",
        markers=True,
        title="Nombre mensuel de diagnostics DPE enregistrés",
        labels={
            "mois": "Mois d’établissement du diagnostic",
            "nombre_diagnostics": "Diagnostics ADEME datés",
        },
    )
    incomplete = monthly[monthly["mois_incomplet"]]
    if not incomplete.empty:
        figure.add_scatter(
            x=incomplete["mois"],
            y=incomplete["nombre_diagnostics"],
            mode="markers",
            marker={"color": "#d62728", "size": 10, "symbol": "diamond"},
            name="Mois incomplet",
            hovertemplate="%{x|%B %Y}<br>%{y} diagnostics<br>Mois incomplet<extra></extra>",
        )
        month_labels = ", ".join(incomplete["mois"].dt.strftime("%B %Y"))
        st.warning(f"Le graphique inclut le ou les mois incomplets : {month_labels}.")
    figure.update_layout(height=520, xaxis_title="Mois", yaxis_title="Nombre de diagnostics ADEME datés")
    st.plotly_chart(figure, width="stretch", height=520, config={"displayModeBar": False})
    missing_dates = int(filtered["date_etablissement_dpe"].isna().sum())
    st.caption(
        f"Dates manquantes exclues : {_format_count(missing_dates)}. "
        "Le volume de diagnostics enregistrés ne mesure pas l’évolution du parc immobilier. "
        "Source : ADEME."
    )


def _render_characteristics(filtered: pd.DataFrame) -> None:
    period_tab, heating_tab, type_tab = st.tabs(
        ["Construction", "Énergie de chauffage", "Type de logement"]
    )
    with period_tab:
        construction = construction_period_indicators(filtered)
        if construction.empty:
            st.info("Aucun diagnostic ne correspond aux filtres actifs.")
        else:
            figure = build_construction_period_figure(construction)
            figure.update_layout(height=500)
            st.caption(
                "Part F/G parmi les diagnostics classables A–G. Chaque barre indique aussi l’effectif classable. "
                "Source : ADEME."
            )
            st.plotly_chart(figure, width="stretch", height=500, config={"displayModeBar": False})
    with heating_tab:
        heating = heating_energy_label_distribution(filtered)
        if heating.empty:
            st.info("Aucune classe énergétique exploitable ne correspond aux filtres actifs.")
        else:
            figure = build_heating_energy_figure(heating)
            figure.update_layout(height=500)
            st.caption(
                "Part de chaque classe A–G dans sa catégorie. Les effectifs apparaissent dans les libellés et au survol. "
                "Électricité ne distingue pas chauffage direct et pompe à chaleur. Association descriptive, sans causalité. "
                "Source : ADEME."
            )
            st.plotly_chart(figure, width="stretch", height=500, config={"displayModeBar": False})
    with type_tab:
        building = housing_type_indicators(filtered)
        if building.empty:
            st.info("Aucun diagnostic ne correspond aux filtres actifs.")
        else:
            figure = build_housing_type_figure(building)
            figure.update_layout(height=500)
            st.caption(
                "Volumes F/G et parts parmi les diagnostics classables A–G. Les comptes portent sur des diagnostics, pas des logements. "
                "Source : ADEME."
            )
            st.plotly_chart(figure, width="stretch", height=500, config={"displayModeBar": False})


def _render_data_tables(filtered: pd.DataFrame, joined_map: dict) -> None:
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
    st.dataframe(commune_table, width="stretch", hide_index=True)
    with st.expander("Explorer les diagnostics individuels"):
        st.caption("Lignes ADEME après application des filtres globaux.")
        st.dataframe(filtered, width="stretch", hide_index=True)


def main() -> None:
    st.set_page_config(page_title="DPE Insight · Seine-Saint-Denis", page_icon="🏠", layout="wide")
    st.markdown(
        """
        <style>
        .block-container {max-width: 100%; padding-top: .55rem; padding-bottom: .35rem;}
        .period-label {text-align: right; padding-top: 1.15rem; color: #536273; font-size: .9rem;}
        [data-testid="stMetric"] {padding: .1rem .15rem;}
        [data-testid="stTabs"] button {font-weight: 600;}
        @media (min-width: 1200px) and (min-height: 760px) {
          [data-testid="stAppViewContainer"] {height: 100vh; overflow: hidden;}
          [data-testid="stMain"] {height: calc(100vh - 2.5rem); overflow: hidden;}
          [data-testid="stMainBlockContainer"] {height: 100%; overflow: hidden;}
        }
        @media (max-width: 1199px), (max-height: 759px) {
          [data-testid="stMain"] {overflow-y: auto;}
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    try:
        data = get_dashboard_data(str(DEFAULT_DATA_PATH))
    except FileNotFoundError as exc:
        st.error(f"{exc}. Préparez le fichier avec les étapes de téléchargement et de nettoyage du projet.")
        st.stop()
    except (ValueError, OSError) as exc:
        st.error(f"Erreur lors du chargement des données : {exc}")
        st.stop()

    _render_header(data)
    selected_years, selected_types = _render_filters(data)
    filtered = filter_dashboard_data(data, years=selected_years, building_types=selected_types)

    if filtered.empty:
        st.sidebar.info("Aucun diagnostic ne correspond aux filtres sélectionnés.")

    territorial = commune_indicators(filtered)
    joined_map, map_report = join_commune_indicators_to_geojson(territorial)
    if map_report["codes_ademe_sans_geometrie"] or map_report["codes_geometries_sans_indicateur_ademe"]:
        st.warning("La jointure de communes présente des codes sans correspondance. Consultez la table détaillée.")
    valid_codes = [feature["properties"]["code_insee"] for feature in joined_map["features"]]

    if "territorial_selected_code" not in st.session_state:
        st.session_state["territorial_selected_code"] = None
    if "territorial_map_revision" not in st.session_state:
        st.session_state["territorial_map_revision"] = 0
    map_key = f"territorial_commune_map_{st.session_state['territorial_map_revision']}"

    def capture_commune_selection() -> None:
        event = st.session_state.get(map_key)
        st.session_state["territorial_selected_code"] = selected_commune_code_from_event(event, valid_codes)

    selected_code = st.sidebar.selectbox(
        "Commune à consulter",
        options=[None, *valid_codes],
        format_func=lambda code: (
            "Aucune commune sélectionnée"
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
    st.sidebar.button(
        "Réinitialiser la commune",
        key="territorial_reset_map_selection",
        on_click=_reset_commune_map_selection,
        help="Effacer la commune sélectionnée sur la carte.",
        use_container_width=True,
    )
    selected = selected_commune_details(joined_map, selected_code)
    if selected is not None:
        st.sidebar.divider()
        st.sidebar.markdown(f"**{selected.get('nom_commune') or selected_code}**")
        if selected["nombre_diagnostics_exploitables"] is None:
            st.sidebar.caption("Aucun diagnostic sous les filtres actifs.")
        else:
            st.sidebar.metric("Diagnostics F/G", _format_count(selected["nombre_diagnostics_fg"]))
            st.sidebar.metric("Diagnostics classables A–G", _format_count(selected["nombre_diagnostics_exploitables"]))
            selected_share = selected["part_fg_pct"]
            st.sidebar.caption(
                "Part F/G : indisponible"
                if selected_share is None
                else f"Part F/G parmi les classes A–G : {selected_share:.2f} %"
            )

    overview_tab, temporal_tab, characteristics_tab, data_tab = st.tabs(
        ["Vue d’ensemble", "Évolution mensuelle", "Caractéristiques", "Données détaillées"]
    )
    with overview_tab:
        if filtered.empty:
            st.warning("Aucun diagnostic ne correspond aux filtres sélectionnés.")
        _render_overview(filtered, joined_map, valid_codes, map_key)
        st.caption(
            "Source : ADEME et contours IGN ADMIN EXPRESS COG CARTO. Les chiffres comptent des diagnostics, "
            "pas des logements uniques. La part F/G ne mesure pas la prévalence dans le parc immobilier."
        )
    with temporal_tab:
        _render_temporal_analysis(filtered)
    with characteristics_tab:
        st.caption("Comparaisons descriptives. Elles ne démontrent pas de lien de causalité.")
        _render_characteristics(filtered)
    with data_tab:
        _render_data_tables(filtered, joined_map)


if __name__ == "__main__":
    main()
