"""Data access helpers for the Streamlit dashboard."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_PATH = ROOT / "data" / "processed" / "dpe_93_clean.csv.gz"
DISPLAY_COLUMNS = (
    "numero_dpe",
    "date_etablissement_dpe",
    "annee_dpe",
    "code_insee_ban",
    "commune",
    "type_batiment",
    "etiquette_dpe",
)
REQUIRED_COLUMNS = ("date_etablissement_dpe", "code_insee_ban")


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
