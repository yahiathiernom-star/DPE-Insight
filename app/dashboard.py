"""Point d'entrée Streamlit du dashboard DPE Insight."""

import streamlit as st

from app.data import DEFAULT_DATA_PATH, load_dashboard_data


@st.cache_data(show_spinner="Chargement des diagnostics…")
def get_dashboard_data(path: str):
    """Cache les données par chemin de fichier."""
    return load_dashboard_data(path)


def main() -> None:
    st.set_page_config(page_title="DPE Insight", page_icon="🏠", layout="wide")
    st.title("DPE Insight")
    st.subheader("Diagnostics de performance énergétique en Seine-Saint-Denis (93)")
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

    years = sorted(data["annee_dpe"].dropna().astype(int).unique().tolist())
    selected_years = years
    if years:
        selected_years = st.sidebar.multiselect(
            "Année du diagnostic", options=years, default=years
        )
    else:
        st.sidebar.info("Aucune année de diagnostic disponible.")

    filtered = data[data["annee_dpe"].isin(selected_years)] if years else data.iloc[0:0]
    first, second = st.columns(2)
    first.metric("Diagnostics disponibles", f"{len(filtered):,}".replace(",", " "))
    second.metric(
        "Communes couvertes",
        f"{filtered['code_insee_ban'].nunique(dropna=True):,}".replace(",", " "),
    )
    st.subheader("Aperçu des données")
    st.dataframe(filtered, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
