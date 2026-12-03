"""Overview metrics and aggregations used by the dashboard."""

import pandas as pd

from src.cleaning import LABELS, PASSOIRE_LABELS
from src.join_insee_ademe import COMMUNE_CODE_MAPPING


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


def commune_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Aggregate exploitable DPE classes by normalized INSEE commune code.

    Rows with missing or non-department-93 commune codes are excluded. The
    former Pierrefitte code is harmonized using the existing project mapping.
    """
    work = data.copy()
    codes = work["code_insee_ban"].astype("string").str.strip()
    valid_codes = codes.str.fullmatch(r"93\d{3}", na=False)
    work = work.loc[valid_codes].copy()
    if work.empty:
        return pd.DataFrame(
            columns=[
                "code_insee",
                "commune",
                "nombre_diagnostics_exploitables",
                "nombre_diagnostics_fg",
                "part_fg_pct",
            ]
        )

    work["code_insee"] = codes.loc[valid_codes].replace(COMMUNE_CODE_MAPPING)
    valid_classes = work["etiquette_dpe"].isin(LABELS)
    work["_exploitable"] = valid_classes
    work["_fg"] = work["etiquette_dpe"].isin(PASSOIRE_LABELS) & valid_classes

    aggregations = {
        "nombre_diagnostics_exploitables": ("_exploitable", "sum"),
        "nombre_diagnostics_fg": ("_fg", "sum"),
    }
    if "commune" in work.columns:
        aggregations["commune"] = (
            "commune",
            lambda values: values.dropna().mode().iloc[0]
            if not values.dropna().empty
            else pd.NA,
        )
    result = work.groupby("code_insee", as_index=False).agg(**aggregations)
    if "commune" not in result.columns:
        result["commune"] = pd.NA
    result["part_fg_pct"] = (
        result["nombre_diagnostics_fg"]
        .div(result["nombre_diagnostics_exploitables"].replace(0, float("nan")))
        .mul(100)
        .round(2)
    )
    result = result.sort_values(
        ["nombre_diagnostics_fg", "part_fg_pct", "code_insee"],
        ascending=[False, False, True],
        na_position="last",
    ).reset_index(drop=True)
    return result[
        [
            "code_insee",
            "commune",
            "nombre_diagnostics_exploitables",
            "nombre_diagnostics_fg",
            "part_fg_pct",
        ]
    ]
