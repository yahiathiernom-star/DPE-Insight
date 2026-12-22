"""One-screen Streamlit dashboard for DPE Insight."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
    heating_energy_indicators,
    housing_type_indicators,
    monthly_diagnostic_counts,
    overview_metrics,
)
from app.visualizations import (
    build_construction_period_figure,
    build_heating_energy_figure,
    build_housing_type_figure,
    build_housing_type_share_figure,
)


@st.cache_data(show_spinner="Chargement des diagnostics…")
def get_dashboard_data(path: str) -> pd.DataFrame:
    """Cache les données par chemin de fichier."""
    return load_dashboard_data(path)


def _format_count(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def _format_percentage(value: object) -> str:
    """Display missing shares explicitly instead of rendering NaN%."""
    if pd.isna(value):
        return "Indisponible"
    return f"{float(value):.2f} %"


def _reset_commune_map_selection() -> None:
    st.session_state["territorial_selected_code"] = None
    st.session_state["territorial_map_revision"] += 1


def _render_header(data: pd.DataFrame) -> None:
    first, last = data["date_etablissement_dpe"].min(), data["date_etablissement_dpe"].max()
    period = "Période ADEME indisponible"
    if pd.notna(first) and pd.notna(last):
        period = f"DPE établis de {first:%m/%Y} à {last:%m/%Y}"

    title_column, period_column = st.columns([3.2, 1], vertical_alignment="center")
    title_column.markdown(
        "<div class='publication-brand'><span>DPE·INSIGHT</span><i></i><small>OBSERVATOIRE TERRITORIAL · SEINE-SAINT-DENIS</small></div>",
        unsafe_allow_html=True,
    )
    period_column.markdown(
        f"<div class='publication-period'><span>PÉRIODE DES DONNÉES</span><strong>{period}</strong></div>",
        unsafe_allow_html=True,
    )


def _render_filters(data: pd.DataFrame) -> tuple[list, list | None]:
    st.sidebar.header("Explorer les données")
    st.sidebar.caption("Les filtres s’appliquent à toutes les vues.")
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
    selected_code = st.session_state.get("territorial_selected_code")
    selected = selected_commune_details(joined_map, selected_code)

    st.markdown(
        "<div class='story-heading'><div><div class='section-kicker'>LA PERFORMANCE ÉNERGÉTIQUE EN SEINE-SAINT-DENIS</div>"
        "<h2>Où se concentrent les diagnostics F/G&nbsp;?</h2></div>"
        "<p>Une lecture territoriale des diagnostics énergétiques enregistrés par l’ADEME.</p></div>",
        unsafe_allow_html=True,
    )

    metric_columns = st.columns([1.25, 1, 1.15], gap="medium")
    metric_values = [
        ("Diagnostics analysés", _format_count(metrics["diagnostics"]), f"{metrics['communes']} communes couvertes"),
        ("Diagnostics classés F/G", _format_count(metrics["diagnostics_fg"]), "Étiquette énergie F ou G"),
        ("Part F/G parmi les A–G", "Indisponible" if metrics["part_fg_pct"] is None else f"{metrics['part_fg_pct']:.2f} %", f"{_format_count(int(filtered['etiquette_dpe'].isin(list('ABCDEFG')).sum()))} diagnostics classables A–G"),
    ]
    for index, (column, (label, value, caption)) in enumerate(zip(metric_columns, metric_values)):
        column.markdown(
            f"<div class='story-kpi story-kpi-{index + 1}'><span>{label}</span><strong>{value}</strong><small>{caption}</small></div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='story-rule'></div>", unsafe_allow_html=True)
    distribution_column, territorial_column = st.columns([32, 68], gap="large", vertical_alignment="top")
    with distribution_column:
        st.markdown("<div class='section-kicker'>01 · LES ÉTIQUETTES</div><h3 class='story-subhead'>Distribution A–G</h3>", unsafe_allow_html=True)
        class_order = list("ABCDEFG")
        class_lookup = classes.set_index("classe") if not classes.empty else pd.DataFrame()
        for class_name in class_order:
            if not classes.empty and class_name in class_lookup.index:
                count = int(class_lookup.loc[class_name, "nombre_diagnostics"])
            else:
                count = 0
            st.markdown(
                f"<div class='energy-row energy-{class_name.lower()}'><b>{class_name}</b><span><i style='width:{(count / max(1, int(classes['nombre_diagnostics'].max())) * 100):.1f}%'></i></span><strong>{_format_count(count)}</strong></div>",
                unsafe_allow_html=True,
            )
        st.markdown("<div class='chart-note'>Effectifs des diagnostics classés de A à G.</div>", unsafe_allow_html=True)

    with territorial_column:
        st.markdown("<div class='section-kicker'>02 · LES TERRITOIRES</div><h3 class='story-subhead'>La géographie des diagnostics F/G</h3>", unsafe_allow_html=True)
        territorial = commune_indicators(filtered)
        def ranking_frame(sort_by: str) -> pd.DataFrame:
            ranked = territorial.dropna(subset=[sort_by]).sort_values(
                [sort_by, "nombre_diagnostics_exploitables", "code_insee"],
                ascending=[False, False, True], kind="stable",
            ).head(5).copy()
            ranked["libelle_commune"] = ranked.apply(
                lambda row: f"{row['commune']} ({row['code_insee']})" if pd.notna(row["commune"]) else row["code_insee"],
                axis=1,
            )
            ranked["part_fg_label"] = ranked["part_fg_pct"].map(_format_percentage)
            return ranked.sort_values(sort_by, kind="stable")
        map_column, ranking_column = st.columns([62, 38], gap="large", vertical_alignment="top")

        def capture_commune_selection() -> None:
            st.session_state["territorial_selected_code"] = selected_commune_code_from_event(
                st.session_state.get(map_key), valid_codes
            )

        with map_column:
            st.plotly_chart(
                build_commune_choropleth(joined_map, height=335),
                width="stretch",
                height=335,
                key=map_key,
                on_select=capture_commune_selection,
                selection_mode="points",
                config={"scrollZoom": False, "displaylogo": False, "displayModeBar": False},
                alt="Carte des communes, colorées selon le nombre de diagnostics DPE F/G.",
            )
        with ranking_column:
            with st.container(key="overview-ranking-panel"):
                volume_tab, share_tab = st.tabs(["Par volume", "Par part"])
                for tab, sort_by, title, x_label in [
                    (volume_tab, "nombre_diagnostics_fg", "Top 5 · volume F/G", "Diagnostics F/G"),
                    (share_tab, "part_fg_pct", "Top 5 · part F/G parmi les A–G", "Part F/G (%)"),
                ]:
                    with tab:
                        top = ranking_frame(sort_by)
                        st.markdown(f"<div class='chart-note'>{title}. Effectif classable A–G indiqué avec chaque commune.</div>", unsafe_allow_html=True)
                        if not top.empty:
                            ranking = px.bar(
                                top, x=sort_by, y="libelle_commune", orientation="h",
                                custom_data=["nombre_diagnostics_fg", "nombre_diagnostics_exploitables", "part_fg_label"],
                                labels={sort_by: x_label, "libelle_commune": "Commune"},
                            )
                            ranking.update_traces(
                                marker_color="#727a50", cliponaxis=False,
                                text=[f"n={_format_count(int(n))}" for n in top["nombre_diagnostics_exploitables"]],
                                textposition="outside", textfont={"size": 9, "color": "#282b27"},
                                hovertemplate="<b>%{y}</b><br>Diagnostics F/G : %{customdata[0]:,}<br>Diagnostics classables A–G : %{customdata[1]:,}<br>Part F/G : %{customdata[2]}<extra></extra>",
                            )
                            ranking.update_layout(height=335, margin={"l": 8, "r": 45, "t": 4, "b": 22}, xaxis_title=None, yaxis_title=None, showlegend=False)
                            if sort_by == "part_fg_pct":
                                ranking.update_xaxes(ticksuffix=" %", range=[0, max(10, float(top[sort_by].max()) * 1.25)])
                            else:
                                ranking.update_xaxes(tickformat="~s", nticks=4)
                            ranking.update_yaxes(tickfont={"size": 10}, showgrid=False, automargin=True, autorange="reversed")
                            st.plotly_chart(ranking, width="stretch", height=335, config={"displayModeBar": False})

    with st.container(key="overview-commune-focus"):
        st.markdown("<div class='focus-eyebrow'>03 · FOCUS COMMUNAL <span>Lecture locale</span></div>", unsafe_allow_html=True)
        if selected is None:
            st.markdown(
                "<div class='focus-empty'><strong>Explorez une commune</strong><span>Sélectionnez-la sur la carte pour afficher son volume F/G, sa base classifiable et sa part.</span></div>",
                unsafe_allow_html=True,
            )
        elif selected["nombre_diagnostics_exploitables"] is None:
            focus_name = selected.get("nom_commune") or selected_code
            st.markdown(f"<div class='focus-empty'><strong>{focus_name} · {selected_code}</strong><span>Aucun diagnostic ne correspond aux filtres actifs.</span></div>", unsafe_allow_html=True)
        else:
            focus_name = selected.get("nom_commune") or selected_code
            share = selected["part_fg_pct"]
            name_col, indicators_col = st.columns([.72, 1.8], gap="medium", vertical_alignment="center")
            name_col.markdown(f"<div class='focus-name'><strong>{focus_name}</strong><span>Code INSEE · {selected_code}</span></div>", unsafe_allow_html=True)
            with indicators_col:
                focus_kpis = st.columns([1, 1.15, 1], gap="small")
                focus_kpis[0].markdown(f"<div class='focus-kpi'><span>Diagnostics F/G</span><strong>{_format_count(selected['nombre_diagnostics_fg'])}</strong></div>", unsafe_allow_html=True)
                focus_kpis[1].markdown(f"<div class='focus-kpi'><span>Diagnostics classables A–G</span><strong>{_format_count(selected['nombre_diagnostics_exploitables'])}</strong></div>", unsafe_allow_html=True)
                focus_kpis[2].markdown(f"<div class='focus-kpi focus-kpi-share'><span>Part F/G parmi les A–G</span><strong>{'Indisponible' if share is None else f'{share:.2f} %'}</strong></div>", unsafe_allow_html=True)


def _render_temporal_analysis(filtered: pd.DataFrame) -> None:
    monthly = monthly_diagnostic_counts(filtered)
    if monthly.empty:
        st.info("Aucune date de diagnostic exploitable pour tracer l’évolution mensuelle.")
        return
    monthly["part_fg_label"] = monthly["part_fg_pct"].map(_format_percentage)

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
    monthly_custom = monthly[["nombre_diagnostics_exploitables", "nombre_diagnostics_fg", "part_fg_label"]].to_numpy()
    figure.update_traces(
        line={"color": "#727a50", "width": 3}, marker={"color": "#727a50", "size": 7},
        customdata=monthly_custom,
        hovertemplate="%{x|%B %Y}<br>Diagnostics datés : %{y:,}<br>Classables A–G : %{customdata[0]:,}<br>Diagnostics F/G : %{customdata[1]:,}<br>Part F/G : %{customdata[2]}<extra></extra>",
    )
    incomplete = monthly[monthly["mois_incomplet"]]
    if not incomplete.empty:
        figure.add_scatter(
            x=incomplete["mois"],
            y=incomplete["nombre_diagnostics"],
            mode="markers",
            marker={"color": "#c85f48", "size": 10, "symbol": "diamond", "line": {"color": "#fffefa", "width": 1}},
            name="Mois incomplet",
            customdata=incomplete[["nombre_diagnostics_exploitables", "nombre_diagnostics_fg", "part_fg_label"]].to_numpy(),
            hovertemplate="%{x|%B %Y}<br>Diagnostics datés : %{y:,}<br>Classables A–G : %{customdata[0]:,}<br>Diagnostics F/G : %{customdata[1]:,}<br>Part F/G : %{customdata[2]}<br>Mois incomplet<extra></extra>",
        )
        month_labels = ", ".join(incomplete["mois"].dt.strftime("%B %Y"))
        st.warning(f"Le graphique inclut le ou les mois incomplets : {month_labels}.")
    figure.update_layout(height=410, xaxis_title="Mois", yaxis_title="Diagnostics ADEME datés")
    share_figure = px.line(
        monthly, x="mois", y="part_fg_pct", markers=True,
        title="Part mensuelle des diagnostics F/G",
        labels={"mois": "Mois d’établissement du diagnostic", "part_fg_pct": "Part F/G parmi A–G (%)"},
    )
    share_figure.update_traces(
        line={"color": "#c85f48", "width": 3}, marker={"color": "#c85f48", "size": 7},
        customdata=monthly[["nombre_diagnostics_exploitables", "nombre_diagnostics_fg", "nombre_diagnostics", "part_fg_label"]].to_numpy(),
        hovertemplate="%{x|%B %Y}<br>Part F/G parmi les A–G : %{customdata[3]}<br>Classables A–G : %{customdata[0]:,}<br>Diagnostics F/G : %{customdata[1]:,}<br>Diagnostics datés : %{customdata[2]:,}<extra></extra>",
    )
    if not incomplete.empty:
        share_figure.add_scatter(
            x=incomplete["mois"], y=incomplete["part_fg_pct"], mode="markers",
            marker={"color": "#c85f48", "size": 10, "symbol": "diamond", "line": {"color": "#fffefa", "width": 1}},
            customdata=incomplete[["nombre_diagnostics_exploitables", "nombre_diagnostics_fg", "nombre_diagnostics", "part_fg_label"]].to_numpy(),
            name="Mois incomplet", hovertemplate="%{x|%B %Y}<br>Part F/G parmi les A–G : %{customdata[3]}<br>Classables A–G : %{customdata[0]:,}<br>Diagnostics F/G : %{customdata[1]:,}<br>Diagnostics datés : %{customdata[2]:,}<br>Mois incomplet<extra></extra>",
        )
    share_figure.update_layout(height=410, xaxis_title="Mois", yaxis_title="Part F/G parmi A–G (%)")
    share_figure.update_yaxes(ticksuffix=" %")
    count_column, share_column = st.columns(2, gap="medium")
    with count_column, st.container(border=True):
        st.plotly_chart(figure, width="stretch", height=410, config={"displayModeBar": False})
    with share_column, st.container(border=True):
        st.plotly_chart(share_figure, width="stretch", height=410, config={"displayModeBar": False})
    with st.expander("Détail mensuel des effectifs et parts"):
        monthly_table = monthly.rename(
            columns={
                "mois": "Mois",
                "nombre_diagnostics": "Diagnostics datés",
                "nombre_diagnostics_exploitables": "Diagnostics classables A–G",
                "nombre_diagnostics_fg": "Diagnostics F/G",
                "part_fg_pct": "Part F/G parmi les A–G (%)",
                "mois_incomplet": "Mois incomplet",
            }
        )
        monthly_table["Part F/G parmi les A–G (%)"] = monthly_table[
            "Part F/G parmi les A–G (%)"
        ].map(_format_percentage)
        st.dataframe(monthly_table, width="stretch", hide_index=True)
    missing_dates = int(filtered["date_etablissement_dpe"].isna().sum())
    st.caption(
        f"Dates manquantes exclues : {_format_count(missing_dates)}. "
        "Les mois signalés incomplets sont marqués sur les courbes et rappelés ci-dessus. La part utilise les diagnostics classables A–G comme dénominateur. Les volumes et parts décrivent les DPE enregistrés, pas l’évolution du parc immobilier. "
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
                "Part F/G = diagnostics classés F ou G ÷ diagnostics classables A–G ; chaque barre indique cet effectif. "
                "Les périodes manquantes sont regroupées sous « Non renseigné ». La comparaison utilise la période de construction déclarée ; les incohérences entre année et période sont documentées dans les contrôles qualité et ne sont pas corrigées ici. "
                "Source : ADEME."
            )
            with st.container(border=True):
                st.plotly_chart(figure, width="stretch", height=500, config={"displayModeBar": False})
    with heating_tab:
        heating = heating_energy_label_distribution(filtered)
        heating_summary = heating_energy_indicators(filtered).rename(
            columns={
                "energie_chauffage": "Énergie principale",
                "nombre_diagnostics": "Diagnostics totaux",
                "nombre_diagnostics_exploitables": "Diagnostics classables A–G",
                "nombre_diagnostics_fg": "Diagnostics F/G",
                "part_fg_pct": "Part F/G parmi A–G (%)",
            }
        )
        if heating.empty:
            st.info("Aucune classe énergétique exploitable ne correspond aux filtres actifs.")
        else:
            st.caption(
                "Part de chaque classe A–G dans les diagnostics classables A–G de la catégorie ; l’effectif classable est indiqué dans chaque libellé et au survol. "
                "Le graphique masque « Autre » et « Non renseigné » ; leurs effectifs restent dans le tableau ci-dessous. Électricité ne distingue pas chauffage direct et pompe à chaleur. Les différences observées sont descriptives et ne démontrent pas de causalité. "
                "Source : ADEME."
            )
            with st.container(border=True):
                figure = build_heating_energy_figure(heating)
                figure.update_layout(height=500)
                st.plotly_chart(figure, width="stretch", height=500, config={"displayModeBar": False})
        st.markdown("#### Effectifs par catégorie de chauffage")
        st.dataframe(heating_summary, width="stretch", hide_index=True)
    with type_tab:
        building = housing_type_indicators(filtered)
        if building.empty:
            st.info("Aucun diagnostic ne correspond aux filtres actifs.")
        else:
            st.caption(
                "Maison et appartement correspondent à des DPE de logement. Un DPE « immeuble » porte sur un bâtiment entier et n’est pas directement comparable à un DPE de logement. Les comptes portent sur des diagnostics, pas des logements uniques. Source : ADEME."
            )
            dwellings = building[building["type_batiment"].isin(["maison", "appartement"])]
            st.markdown("### Diagnostics F/G selon le type de logement")
            volume_col, share_col = st.columns(2, gap="medium")
            with volume_col, st.container(border=True):
                st.markdown("#### Nombre de diagnostics classés F ou G")
                figure = build_housing_type_figure(dwellings)
                figure.update_layout(height=430)
                st.plotly_chart(figure, width="stretch", height=430, config={"displayModeBar": False})
            with share_col, st.container(border=True):
                st.markdown("#### Part des diagnostics classés F ou G")
                figure = build_housing_type_share_figure(dwellings)
                figure.update_layout(height=430)
                st.plotly_chart(figure, width="stretch", height=430, config={"displayModeBar": False})
            buildings = building[building["type_batiment"] == "immeuble"]
            if not buildings.empty:
                row = buildings.iloc[0]
                st.markdown("#### DPE à l’échelle de l’immeuble")
                metric_columns = st.columns(4)
                metric_columns[0].metric("Diagnostics totaux", _format_count(int(row["nombre_diagnostics"])))
                metric_columns[1].metric("Diagnostics classables A–G", _format_count(int(row["nombre_diagnostics_exploitables"])))
                metric_columns[2].metric("Diagnostics F/G", _format_count(int(row["nombre_diagnostics_fg"])))
                share_value = row["part_fg_pct"]
                metric_columns[3].metric("Part F/G parmi A–G", "Indisponible" if pd.isna(share_value) else f"{share_value:.2f} %")


def _render_data_tables(filtered: pd.DataFrame, joined_map: dict) -> None:
    st.markdown("### Indicateurs par commune")
    st.caption("Effectifs de diagnostics observés sous les filtres actifs. Les communes sans résultat restent présentes.")
    commune_table = pd.DataFrame(
        [feature["properties"] for feature in joined_map["features"]]
    ).rename(
        columns={
            "code_insee": "Code INSEE",
            "nom_commune": "Commune",
            "nombre_diagnostics": "Diagnostics totaux",
            "nombre_diagnostics_exploitables": "Diagnostics classables A–G",
            "nombre_diagnostics_fg": "Diagnostics F/G",
            "part_fg_pct": "Part F/G parmi les classes A–G (%)",
        }
    )
    share_column = "Part F/G parmi les classes A–G (%)"
    commune_table[share_column] = commune_table[share_column].map(_format_percentage)
    with st.container(border=True):
        st.dataframe(
            commune_table,
            width="stretch",
            hide_index=True,
            height=440,
            column_config={
                "Code INSEE": st.column_config.TextColumn("Code INSEE", width="small"),
                "Commune": st.column_config.TextColumn("Commune", width="medium"),
                "Diagnostics totaux": st.column_config.NumberColumn("Diagnostics totaux", format="localized"),
                "Diagnostics classables A–G": st.column_config.NumberColumn("Diagnostics classables A–G", format="localized"),
                "Diagnostics F/G": st.column_config.NumberColumn("Diagnostics F/G", format="localized"),
                "Part F/G parmi les classes A–G (%)": st.column_config.TextColumn("Part F/G parmi les classes A–G"),
            },
        )
    with st.expander("Explorer les diagnostics individuels"):
        st.caption("Lignes ADEME après application des filtres globaux.")
        st.dataframe(filtered, width="stretch", hide_index=True, height=520)


def main() -> None:
    st.set_page_config(page_title="DPE Insight · Seine-Saint-Denis", page_icon="🏠", layout="wide")
    px.defaults.template = go.layout.Template(
        layout={
            "paper_bgcolor": "#fbfaf6",
            "plot_bgcolor": "#fffefa",
            "font": {"family": "Arial, Helvetica, sans-serif", "color": "#282b27", "size": 13},
            "title": {"font": {"color": "#282b27", "size": 20}},
            "xaxis": {"color": "#454840", "gridcolor": "#e5e2d8", "linecolor": "#c9c6ba", "zerolinecolor": "#c9c6ba", "tickfont": {"size": 12}},
            "yaxis": {"color": "#454840", "gridcolor": "#e5e2d8", "linecolor": "#c9c6ba", "zerolinecolor": "#c9c6ba", "tickfont": {"size": 12}},
        }
    )
    px.defaults.color_discrete_sequence = ["#727a50", "#e77962"]
    st.markdown(
        """
        <style>
        :root {--ink:#282b27;--muted:#55584f;--paper:#fbfaf6;--olive:#727a50;--coral:#c85f48;--pale:#f3e2d6;--line:#d5d2c7;}
        .stApp {background:var(--paper); color:var(--ink);}
        [data-testid="stHeader"] {display:none;}
        [data-testid="stAppViewContainer"] > .main {margin-top:0;}
        [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li, [data-testid="stCaptionContainer"] {color:var(--ink);}
        [data-testid="stWidgetLabel"] p {color:var(--ink); font-weight:650;}
        [data-testid="stAlert"] {color:var(--ink); border-radius:10px;}
        .block-container {max-width:1720px; padding:.3rem clamp(1.25rem,3vw,3.5rem) .2rem;}
        [data-testid="stMainBlockContainer"] > div {gap:.22rem;}
        [data-testid="stVerticalBlock"] {gap:.28rem;}
        h1,h2,h3 {color:var(--ink); letter-spacing:-.035em;}
        h1 {font-size:clamp(1.8rem,2.35vw,2.35rem); line-height:1; margin:0;}
        h2 {font-size:1.45rem; margin:.2rem 0 .35rem;}
        h3 {font-size:1.18rem; margin:.15rem 0 .3rem;}
        p,label {font-size:1rem;}
        .eyebrow {color:var(--olive); text-transform:uppercase; letter-spacing:.12em; font-size:.67rem; font-weight:750; margin-bottom:.18rem;}
        .period-label {text-align:right; padding:.4rem .7rem; background:var(--pale); border:1px solid #dec8bb; border-radius:14px; color:var(--ink); font-size:.95rem; font-weight:650; line-height:1.5;}
        .period-label span {color:#55584f; font-size:.68rem; letter-spacing:.12em;}
        [data-testid="stSidebar"] {background:#f1f0e8; border-right:1px solid #d1cec2;}
        [data-testid="stSidebar"] h2 {font-size:1.15rem; margin-top:.5rem;}
        [data-testid="stSidebar"] [data-testid="stMetric"] {background:#fbfaf6; border:1px solid #d5d2c7; border-radius:10px; padding:.7rem; margin:.5rem 0;}
        [data-testid="stMetric"] {padding:.15rem .55rem; margin:0;}
        [data-testid="stMetricLabel"] {font-size:.82rem;}
        [data-testid="stMetricValue"] {font-size:clamp(1.45rem,1.8vw,1.85rem); line-height:1.05;}
        [data-testid="stMetricDelta"] {display:none;}
        [data-testid="stCaptionContainer"] {font-size:.78rem; line-height:1.25;}
        [data-testid="stMetricLabel"] {color:#454840; font-weight:650; font-size:1rem;}
        [data-testid="stMetricValue"] {color:#a84937; letter-spacing:-.045em; font-size:clamp(1.9rem,2.6vw,2.7rem);}
        [data-testid="stCaptionContainer"] {color:#4a4d45; font-size:.9rem; line-height:1.45;}
        [data-testid="stTabs"] [role="tablist"] {gap:.4rem; border-bottom:1px solid var(--line);}
        [data-testid="stTabs"] button {font-weight:650; color:var(--muted); padding:.45rem .75rem;}
        [data-testid="stTabs"] button[aria-selected="true"] {color:var(--olive);}
        [data-testid="stTabs"] [data-baseweb="tab-highlight"] {background:var(--coral); height:3px;}
        div[data-testid="stVerticalBlockBorderWrapper"] {background:#fffefa; border:1px solid #d2cfc3; border-radius:12px; padding:.16rem .4rem;}
        [data-testid="st-key-overview-page"] {font-family:Georgia, "Times New Roman", serif;}
        [data-testid="st-key-overview-page"] [data-testid="stVerticalBlock"] {gap:.22rem;}
        [data-testid="st-key-overview-page"] [data-testid="stVerticalBlockBorderWrapper"] {background:transparent; border:0; border-radius:0; padding:0;}
        [data-testid="st-key-overview-page"] h2.story-title {font-family:Georgia, "Times New Roman", serif;}
        .publication-brand {display:flex; align-items:center; gap:.7rem; color:var(--ink);}
        .publication-brand span {font-family:Georgia, "Times New Roman", serif; font-weight:700; font-size:1.04rem; letter-spacing:-.04em;}
        .publication-brand i {height:1.2rem; border-left:1px solid var(--olive);}
        .publication-brand small {font-family:Arial, sans-serif; color:var(--muted); font-size:.62rem; letter-spacing:.12em;}
        .publication-period {text-align:right; display:flex; flex-direction:column; gap:.12rem;}
        .publication-period span {font:700 .59rem Arial,sans-serif; color:var(--olive); letter-spacing:.13em;}
        .publication-period strong {font:600 .78rem Arial,sans-serif; color:var(--ink);}
        [data-testid="st-key-overview-page"] {--story-gap:1rem;}
        [data-testid="st-key-overview-page"] [data-testid="stHorizontalBlock"] {gap:var(--story-gap);}
        .story-heading {display:flex; align-items:end; justify-content:space-between; gap:2rem; margin:.7rem 0 1rem;}
        .story-heading h2 {font:500 clamp(1.75rem,2.4vw,2.45rem)/1.05 Georgia,"Times New Roman",serif; letter-spacing:-.045em; margin:.1rem 0 0;}
        .story-heading p {max-width:19rem; color:var(--muted); font:normal .88rem/1.35 Arial,sans-serif; margin:0 1rem .15rem 0;}
        .story-kpi {display:flex; flex-direction:column; border-left:1px solid var(--line); padding:.28rem 0 .28rem 1.05rem; min-height:5rem; justify-content:center;}
        .story-kpi-1 {border-left:0; padding-left:0;}
        .story-kpi span {font:600 .7rem Arial,sans-serif; color:var(--muted);}
        .story-kpi strong {font:700 clamp(1.65rem,2.1vw,2.15rem)/1.05 Georgia,"Times New Roman",serif; letter-spacing:-.05em; color:var(--ink); margin:.18rem 0;}
        .story-kpi-2 strong {color:var(--olive);}.story-kpi-3 strong {color:#b65440;}
        .story-kpi small {font:normal .68rem Arial,sans-serif; color:var(--muted);}
        .story-rule {border-top:1px solid var(--line); margin:.85rem 0 .55rem;}
        .story-subhead {font:600 1.13rem Georgia,"Times New Roman",serif; margin:.12rem 0 .55rem;}
        .energy-row {display:grid; grid-template-columns:1.5rem 1fr 4rem; align-items:center; gap:.55rem; margin:clamp(.65rem,1.15vh,1.05rem) 0;}
        .energy-row b {font:700 .9rem Arial,sans-serif; color:var(--ink);}
        .energy-row > span {height:.64rem; background:#ece9df; border-radius:99px; overflow:hidden;}
        .energy-row > span i {display:block; height:100%; border-radius:inherit; background:#727a50;}
        .energy-a > span i {background:#168a45}.energy-b > span i {background:#55a84f}.energy-c > span i {background:#a4bf42}.energy-d > span i {background:#d6bd40}.energy-e > span i {background:#e5a144}.energy-f > span i {background:#e77962}.energy-g > span i {background:#b94a3b}
        .energy-row strong {font:600 .72rem Arial,sans-serif; color:var(--ink); text-align:right; font-variant-numeric:tabular-nums;}
        .chart-note {font:normal .66rem/1.35 Arial,sans-serif; color:var(--muted); margin-top:.4rem;}
        [data-testid="st-key-overview-ranking-panel"] {border-left:1px solid var(--line); padding-left:clamp(.8rem,1.5vw,1.4rem); min-height:21rem;}
        .ranking-heading {font:700 .66rem Arial,sans-serif; color:var(--olive); letter-spacing:.1em; margin:.18rem 0 .05rem;}
        .ranking-heading span {font-weight:400; color:var(--muted); letter-spacing:0;}
        [data-testid="st-key-overview-commune-focus"] {border-top:1px solid var(--line); margin-top:.4rem; padding:.55rem .75rem .25rem; background:linear-gradient(90deg,rgba(114,122,80,.045),transparent 70%);}
        .focus-eyebrow {font:700 .61rem Arial,sans-serif; letter-spacing:.12em; color:var(--olive); margin-bottom:.2rem;}
        .focus-eyebrow span {font-weight:400; letter-spacing:0; color:var(--muted); margin-left:.45rem;}
        .focus-empty {min-height:4rem; padding:.4rem 0 .55rem; display:flex; flex-direction:column; justify-content:center; gap:.28rem;}
        .focus-empty strong,.focus-name strong {font:600 1.18rem Georgia,"Times New Roman",serif; color:var(--ink);}
        .focus-empty span,.focus-name span {font:normal .7rem/1.35 Arial,sans-serif; color:var(--muted);}
        .focus-name {display:flex; flex-direction:column; gap:.25rem; min-height:3.7rem;}
        .focus-kpi {display:flex; flex-direction:column; justify-content:center; min-height:3.7rem; border-left:1px solid var(--line); padding-left:.8rem; gap:.22rem;}
        .focus-kpi span {font:normal .69rem Arial,sans-serif; color:var(--muted);}
        .focus-kpi strong {font:600 1.35rem Georgia,"Times New Roman",serif; color:var(--ink); font-variant-numeric:tabular-nums;}
        .focus-kpi-share strong {color:#b65440;}
        [data-testid="st-key-overview-ranking-panel"] [data-testid="stPlotlyChart"] {margin-top:.15rem;}
        [data-testid="st-key-overview-ranking-panel"] .ranking-heading {padding-bottom:.55rem; border-bottom:1px solid var(--line);}
        .focus-empty,.focus-name,.focus-kpi {box-sizing:border-box;}
        @media (min-width: 1500px) and (min-height: 980px) {
          [data-testid="st-key-overview-page"] {--story-gap:1.35rem;}
          .story-heading {margin:1rem 0 1.25rem;}
          .story-kpi {min-height:6rem;}
          .story-rule {margin:1.15rem 0 .8rem;}
          .story-subhead {font-size:1.25rem; margin-bottom:.8rem;}
          .energy-row {margin:1.1rem 0;}
          [data-testid="st-key-overview-ranking-panel"] {min-height:24rem;}
          .focus-empty {min-height:4.5rem;}
          .focus-name,.focus-kpi {min-height:4rem;}
        }
        @media (max-width: 1250px), (max-height: 850px) {
          [data-testid="st-key-overview-page"] {--story-gap:.7rem;}
          .story-heading {margin:.3rem 0 .55rem;}
          .story-kpi {min-height:4.1rem;}
          .energy-row {margin:.5rem 0;}
          [data-testid="st-key-overview-ranking-panel"] {min-height:18rem;}
          .focus-empty {min-height:3.7rem;}
          .focus-name,.focus-kpi {min-height:3.3rem;}
        }
        @media (max-width: 760px) {
          .story-heading {display:block;}
          .story-heading p {margin:.3rem 0 0;}
          .commune-story {align-items:flex-start; flex-direction:column; gap:.45rem;}
        }
        .section-kicker {color:var(--olive); text-transform:uppercase; letter-spacing:.13em; font-size:.62rem; font-weight:750; margin:.25rem 0 .05rem;}
        .territorial-kicker {margin:.3rem 0 0;}
        .commune-lead {padding:.7rem .75rem; margin:.4rem 0; background:#f4e3d8; border-radius:12px; display:flex; flex-direction:column; gap:.15rem;}
        .commune-lead span {font-size:.76rem; color:#55584f; font-weight:650;}
        .commune-lead strong {font-size:2rem; line-height:1.05; letter-spacing:-.04em; color:#a84937;}
        .detail-hint {border-left:3px solid var(--coral); padding:.45rem .6rem; margin:.4rem 0; background:#f8f6ef; color:var(--muted); font-size:.87rem;}
        div[data-testid="stButton"] button {border-radius:9px; border-color:var(--olive); color:#59613c; font-weight:650;}
        div[data-testid="stButton"] button:hover {border-color:var(--coral); color:#a84937; background:#f7ebe5;}
        [data-baseweb="select"] > div {background:#fffefa; border-color:#aaa99b;}
        [data-baseweb="select"] div,[data-baseweb="input"] input {color:var(--ink);}
        [data-testid="stDataFrame"] {border:1px solid var(--line); border-radius:10px; overflow:hidden;}
        hr {border-color:var(--line);}
        @media (max-width: 760px) {
          .block-container {padding:1rem .85rem 2rem;}
          h1 {font-size:2rem;}
          [data-testid="stTabs"] button {font-size:.82rem; padding:.65rem .45rem;}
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

    overview_tab, temporal_tab, characteristics_tab, data_tab = st.tabs(
        ["01 · Vue d’ensemble", "02 · Évolution mensuelle", "03 · Caractéristiques", "04 · Données"]
    )
    with overview_tab:
        with st.container(key="overview-page"):
            if filtered.empty:
                st.warning("Aucun diagnostic ne correspond aux filtres sélectionnés.")
            _render_overview(filtered, joined_map, valid_codes, map_key)
            st.caption("Source : ADEME · Contours IGN ADMIN EXPRESS COG CARTO · comptes de diagnostics, pas de logements uniques.")
    with temporal_tab:
        _render_temporal_analysis(filtered)
    with characteristics_tab:
        st.caption("Comparaisons descriptives. Elles ne démontrent pas de lien de causalité.")
        _render_characteristics(filtered)
    with data_tab:
        _render_data_tables(filtered, joined_map)


if __name__ == "__main__":
    main()
