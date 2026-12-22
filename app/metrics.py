"""Overview metrics and aggregations used by the dashboard."""

import pandas as pd

from src.cleaning import LABELS, PASSOIRE_LABELS, PERIODES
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
        # Use the same validation and 93059 → 93066 harmonization as the map.
        "communes": int(len(commune_indicators(data))),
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
            columns=[
                "mois", "nombre_diagnostics", "nombre_diagnostics_exploitables",
                "nombre_diagnostics_fg", "part_fg_pct", "mois_incomplet",
            ]
        )

    dated["mois"] = dated["date_etablissement_dpe"].dt.to_period("M").dt.to_timestamp()
    if "etiquette_dpe" not in dated.columns:
        dated["etiquette_dpe"] = pd.NA
    classifiable = dated["etiquette_dpe"].isin(LABELS)
    dated["_classifiable"] = classifiable.astype("int64")
    dated["_fg"] = (dated["etiquette_dpe"].isin(PASSOIRE_LABELS) & classifiable).astype("int64")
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
            nombre_diagnostics_exploitables=("_classifiable", "sum"),
            nombre_diagnostics_fg=("_fg", "sum"),
            mois_incomplet=("_incomplet", "any"),
        )
        .sort_values("mois")
        .reset_index(drop=True)
    )
    result["part_fg_pct"] = (
        result["nombre_diagnostics_fg"]
        .div(result["nombre_diagnostics_exploitables"].replace(0, float("nan")))
        .mul(100)
        .round(2)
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
                "nombre_diagnostics",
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
        "nombre_diagnostics": ("etiquette_dpe", "size"),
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
            "nombre_diagnostics",
            "nombre_diagnostics_exploitables",
            "nombre_diagnostics_fg",
            "part_fg_pct",
        ]
    ]


def grouped_fg_indicators(
    data: pd.DataFrame,
    dimension: str,
    category_order: list[str] | None = None,
) -> pd.DataFrame:
    """Return DPE totals, classifiable A–G totals, F/G counts and shares by group."""
    if dimension not in data.columns:
        raise KeyError(f"Dimension absente des données : {dimension}")
    if "etiquette_dpe" not in data.columns:
        raise KeyError("Colonne absente des données : etiquette_dpe")

    work = data[[dimension, "etiquette_dpe"]].copy()
    work[dimension] = work[dimension].astype("string").fillna("Non renseigné")
    classifiable = work["etiquette_dpe"].isin(LABELS)
    work["_classifiable"] = classifiable.astype("int64")
    work["_fg"] = (
        work["etiquette_dpe"].isin(PASSOIRE_LABELS) & classifiable
    ).astype("int64")

    result = (
        work.groupby(dimension, as_index=False, sort=False, observed=True)
        .agg(
            nombre_diagnostics=("etiquette_dpe", "size"),
            nombre_diagnostics_exploitables=("_classifiable", "sum"),
            nombre_diagnostics_fg=("_fg", "sum"),
        )
    )
    result["part_fg_pct"] = (
        result["nombre_diagnostics_fg"]
        .div(result["nombre_diagnostics_exploitables"].replace(0, float("nan")))
        .mul(100)
        .round(2)
    )

    if category_order is not None and not result.empty:
        rank = {category: index for index, category in enumerate(category_order)}
        missing_rank = len(rank)
        result["_order"] = result[dimension].map(rank).fillna(missing_rank)
        result = result.sort_values(["_order", dimension]).drop(columns="_order")
    elif not result.empty:
        result = result.sort_values(dimension, kind="stable")
    return result.reset_index(drop=True)


def construction_period_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Compare F/G DPE counts and shares across the detailed construction periods."""
    return grouped_fg_indicators(
        data,
        "periode_construction",
        category_order=[*PERIODES, "Non renseigné"],
    )


def heating_energy_label_distribution(data: pd.DataFrame) -> pd.DataFrame:
    """Return A–G counts and within-energy shares for each heating category."""
    if "energie_chauffage" not in data.columns:
        raise KeyError("Colonne absente des données : energie_chauffage")
    work = data[["energie_chauffage", "etiquette_dpe"]].copy()
    work["energie_chauffage"] = (
        work["energie_chauffage"].astype("string").fillna("Non renseigné")
    )
    work = work.loc[work["etiquette_dpe"].isin(LABELS)]
    categories = work["energie_chauffage"].drop_duplicates().tolist()
    if not categories:
        return pd.DataFrame(
            columns=[
                "energie_chauffage",
                "classe",
                "nombre_diagnostics",
                "nombre_diagnostics_exploitables",
                "part_pct",
            ]
        )

    counts = work.groupby(
        ["energie_chauffage", "etiquette_dpe"], observed=True
    ).size()
    index = pd.MultiIndex.from_product(
        [categories, LABELS], names=["energie_chauffage", "etiquette_dpe"]
    )
    result = counts.reindex(index, fill_value=0).rename("nombre_diagnostics").reset_index()
    totals = work.groupby("energie_chauffage", observed=True).size()
    result["nombre_diagnostics_exploitables"] = result["energie_chauffage"].map(totals)
    result["part_pct"] = (
        result["nombre_diagnostics"]
        .div(result["nombre_diagnostics_exploitables"].replace(0, float("nan")))
        .mul(100)
        .round(2)
    )
    return result.rename(columns={"etiquette_dpe": "classe"})


def heating_energy_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Return total, classifiable A–G and F/G counts for every heating category."""
    if "energie_chauffage" not in data.columns:
        raise KeyError("Colonne absente des données : energie_chauffage")
    work = data[["energie_chauffage", "etiquette_dpe"]].copy()
    work["energie_chauffage"] = (
        work["energie_chauffage"].astype("string").fillna("Non renseigné")
    )
    classifiable = work["etiquette_dpe"].isin(LABELS)
    work["_classifiable"] = classifiable.astype("int64")
    work["_fg"] = (
        work["etiquette_dpe"].isin(PASSOIRE_LABELS) & classifiable
    ).astype("int64")
    result = work.groupby("energie_chauffage", as_index=False, sort=False).agg(
        nombre_diagnostics=("etiquette_dpe", "size"),
        nombre_diagnostics_exploitables=("_classifiable", "sum"),
        nombre_diagnostics_fg=("_fg", "sum"),
    )
    result["part_fg_pct"] = (
        result["nombre_diagnostics_fg"]
        .div(result["nombre_diagnostics_exploitables"].replace(0, float("nan")))
        .mul(100)
        .round(2)
    )
    return result.sort_values("energie_chauffage", kind="stable").reset_index(drop=True)


def housing_type_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Compare F/G volumes and A–G shares by ADEME building type."""
    return grouped_fg_indicators(data, "type_batiment")
