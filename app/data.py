"""Data access helpers for the Streamlit dashboard."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_PATH = ROOT / "data" / "processed" / "dpe_93_clean.csv.gz"
DISPLAY_COLUMNS = (
    "numero_dpe",
    "date_etablissement_dpe",
    "annee_dpe",
    "etiquette_dpe",
    "code_insee_ban",
    "commune",
    "type_batiment",
    "periode_construction",
    "energie_chauffage",
    "passoire",
    "flag_mois_incomplet",
)
REQUIRED_COLUMNS = ("date_etablissement_dpe", "code_insee_ban")
ALL_VALUES = "__all__"
MISSING_VALUES = "__missing__"


def load_dashboard_data(path: Path = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """Load only the fields needed by the dashboard, preserving INSEE codes."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Fichier de données introuvable : {path}")

    wanted = set(DISPLAY_COLUMNS)
    dtype = {"numero_dpe": str, "code_insee_ban": str}
    try:
        data = pd.read_csv(
            path,
            usecols=lambda column: column in wanted,
            dtype=dtype,
            parse_dates=["date_etablissement_dpe"],
            low_memory=False,
        )
    except (OSError, ValueError, pd.errors.ParserError, EOFError) as exc:
        raise ValueError(f"Impossible de lire le fichier de données : {exc}") from exc

    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        raise ValueError("Colonnes indispensables absentes : " + ", ".join(missing))
    if "annee_dpe" not in data.columns:
        data["annee_dpe"] = data["date_etablissement_dpe"].dt.year.astype("Int64")
    return data


def filter_dashboard_data(
    data: pd.DataFrame,
    years: list | None = None,
    building_types: list | None = None,
) -> pd.DataFrame:
    """Apply the dashboard's global year and building type filters.

    ``None`` or the ``ALL_VALUES`` option means all values. An empty selection
    returns no rows. ``MISSING_VALUES`` explicitly selects null values.
    """
    filtered = data
    if years is not None and ALL_VALUES not in years:
        if not years:
            return filtered.iloc[0:0]
        year_values = [value for value in years if value != MISSING_VALUES]
        mask = filtered["annee_dpe"].isin(year_values)
        if MISSING_VALUES in years:
            mask |= filtered["annee_dpe"].isna()
        filtered = filtered[mask]

    if building_types is not None and ALL_VALUES not in building_types:
        if not building_types:
            return filtered.iloc[0:0]
        type_values = [value for value in building_types if value != MISSING_VALUES]
        mask = filtered["type_batiment"].isin(type_values)
        if MISSING_VALUES in building_types:
            mask |= filtered["type_batiment"].isna()
        filtered = filtered[mask]
    return filtered
