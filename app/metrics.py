"""Overview metrics and aggregations used by the dashboard."""

import pandas as pd

from src.cleaning import LABELS, PASSOIRE_LABELS


def overview_metrics(data: pd.DataFrame) -> dict[str, int | float | None]:
    """Return filtered DPE, F/G, F/G share and commune counts."""
    labels = data["etiquette_dpe"]
    exploitable = labels.isin(LABELS)
    fg = labels.isin(PASSOIRE_LABELS)
    valid_count = int(exploitable.sum())
    fg_count = int((fg & exploitable).sum())
    return {
        "diagnostics": int(len(data)),
        "diagnostics_fg": fg_count,
        "part_fg_pct": round(fg_count / valid_count * 100, 2) if valid_count else None,
        "communes": int(data["code_insee_ban"].nunique(dropna=True)),
    }


def energy_class_counts(data: pd.DataFrame) -> pd.DataFrame:
    """Count diagnostics in A–G order, retaining classes with zero records."""
    counts = data["etiquette_dpe"].value_counts().reindex(LABELS, fill_value=0)
    return pd.DataFrame({"classe": LABELS, "nombre_diagnostics": counts.to_numpy(dtype=int)})


def monthly_diagnostic_counts(data: pd.DataFrame) -> pd.DataFrame:
    """Count records by diagnosis month and retain the incomplete-month flag."""
    dated = data.loc[data["date_etablissement_dpe"].notna()].copy()
    if dated.empty:
        return pd.DataFrame(
            columns=["mois", "nombre_diagnostics", "mois_incomplet"]
        )

    dated["mois"] = dated["date_etablissement_dpe"].dt.to_period("M").dt.to_timestamp()
    if "flag_mois_incomplet" in dated.columns:
        incomplete = dated["flag_mois_incomplet"].fillna(False).astype(bool)
    else:
        # Fallback for compatible cleaned extracts without the persisted quality flag.
        incomplete = dated["mois"].eq(dated["mois"].max())
    dated["_incomplet"] = incomplete
    result = (
        dated.groupby("mois", as_index=False, sort=True)
        .agg(
            nombre_diagnostics=("date_etablissement_dpe", "size"),
            mois_incomplet=("_incomplet", "any"),
        )
        .sort_values("mois")
        .reset_index(drop=True)
    )
    return result
