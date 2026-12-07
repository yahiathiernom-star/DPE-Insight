
"""Nettoyage de l'extraction INSEE des logements du département 93.

Principe :
    - Aucune ligne n'est supprimée.
    - Les modalités statistiques, notamment "_T", sont conservées.
    - Les valeurs suspectes sont signalées par des colonnes flag_*.
    - Les contrôles de périmètre et de cohérence sont réalisés avant export.

Les choix sont documentés dans docs/decisions.md et les anomalies
éventuelles dans docs/anomalies.md.

Usage :
    python src/cleaning_insee.py
    python src/cleaning_insee.py --input data/raw/insee/logements_93_2023.csv.gz --output data/processed/insee/logements_93_2023_clean.csv.gz
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "raw" / "insee" / "logements_93_2023.csv.gz"
DEFAULT_OUTPUT = ROOT / "data" / "processed" / "insee" / "logements_93_2023_clean.csv.gz"

ANNEE_REFERENCE = 2023
DEPARTEMENT = "93"
NB_COMMUNES_ATTENDUES = 39

DIMENSION_COLUMNS = [
    "CARS",
    "BUILD_END",
    "NRG_SRC",
    "TDW",
    "TSH",
    "CARPARK",
    "NOR",
    "OCS",
    "L_STAY",
]

IDENTIFIER_COLUMNS = [
    "CARS",
    "BUILD_END",
    "NRG_SRC",
    "TDW",
    "TSH",
    "CARPARK",
    "RP_MEASURE",
    "GEO",
    "NOR",
    "FREQ",
    "TIME_PERIOD",
    "OCS",
    "L_STAY",
]

REQUIRED_COLUMNS = IDENTIFIER_COLUMNS + ["OBS_VALUE_NIVEAU"]
GEO_PATTERN = r"^\d{4}-COM-(\d{5})$"


def load_raw(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"GEO": "string"})


def check_columns(df: pd.DataFrame) -> pd.DataFrame:
    missing_columns = set(REQUIRED_COLUMNS) - set(df.columns)

    if missing_columns:
        raise ValueError(f"Colonnes manquantes : {sorted(missing_columns)}")

    return df


def check_scope(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("Le fichier INSEE est vide.")

    if df["GEO"].isna().any():
        raise ValueError("Des codes géographiques sont manquants.")

    if (df["TIME_PERIOD"] != ANNEE_REFERENCE).any():
        raise ValueError(f"Le fichier doit contenir uniquement l'année {ANNEE_REFERENCE}.")

    if df.duplicated(subset=IDENTIFIER_COLUMNS).any():
        raise ValueError("Des observations possèdent les mêmes dimensions.")

    return df


def clean_types(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    for column in DIMENSION_COLUMNS + ["RP_MEASURE", "FREQ"]:
        df[column] = df[column].astype("string").str.strip()

    df["GEO"] = df["GEO"].astype("string").str.strip()
    df["TIME_PERIOD"] = pd.to_numeric(df["TIME_PERIOD"], errors="raise").astype("int64")
    df["OBS_VALUE_NIVEAU"] = pd.to_numeric(df["OBS_VALUE_NIVEAU"], errors="raise")

    return df


def normalize_communes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    codes = df["GEO"].str.extract(GEO_PATTERN, expand=False)

    if codes.isna().any():
        raise ValueError("Certains codes GEO ne respectent pas le format attendu.")

    df["code_insee"] = codes

    if not df["code_insee"].str.startswith(DEPARTEMENT).all():
        raise ValueError("Des communes situées hors du département 93 sont présentes.")

    return df


def add_analysis_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["flag_modalite_totale"] = df[DIMENSION_COLUMNS].eq("_T").any(axis=1)
    return df


def add_quality_flags(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["flag_valeur_negative"] = (df["OBS_VALUE_NIVEAU"] < 0).fillna(False)
    df["flag_dimension_manquante"] = df[DIMENSION_COLUMNS].isna().any(axis=1)

    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = check_columns(df)
    df = clean_types(df)
    df = check_scope(df)
    df = normalize_communes(df)
    df = add_analysis_columns(df)
    df = add_quality_flags(df)

    commune_count = df["code_insee"].nunique()

    if commune_count != NB_COMMUNES_ATTENDUES:
        raise ValueError(
            f"{NB_COMMUNES_ATTENDUES} communes attendues, mais {commune_count} trouvées."
        )

    return df


def quality_report(raw: pd.DataFrame, cleaned: pd.DataFrame) -> dict:
    flags = [column for column in cleaned.columns if column.startswith("flag_")]

    return {
        "lignes_brutes": len(raw),
        "lignes_nettoyees": len(cleaned),
        "colonnes_brutes": len(raw.columns),
        "colonnes_finales": len(cleaned.columns),
        "valeurs_manquantes": {
            column: int(value)
            for column, value in cleaned[raw.columns].isna().sum().items()
            if value
        },
        "flags": {
            flag: int(cleaned[flag].sum())
            for flag in flags
        },
        "doublons_dimensions": int(
            cleaned.duplicated(subset=IDENTIFIER_COLUMNS).sum()
        ),
        "communes": int(cleaned["code_insee"].nunique()),
        "annees_reference": sorted(cleaned["TIME_PERIOD"].unique().tolist()),
        "valeur_min": float(cleaned["OBS_VALUE_NIVEAU"].min()),
        "valeur_max": float(cleaned["OBS_VALUE_NIVEAU"].max()),
        "modalites_par_dimension": {
            column: int(cleaned[column].nunique())
            for column in DIMENSION_COLUMNS
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)

    args = parser.parse_args()

    if not args.input.exists():
        parser.error(f"{args.input} introuvable. Lancez d'abord le téléchargement INSEE.")

    print("Chargement des données INSEE...")
    raw = load_raw(args.input)
    print(f"Lignes brutes : {len(raw)}")

    cleaned = clean(raw)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(args.output, index=False, compression="gzip")

    report = quality_report(raw, cleaned)

    report_path = args.output.with_name(
        args.output.name.removesuffix(".csv.gz") + "_report.json"
    )

    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nRapport de qualité :")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nFichier : {args.output}")
    print(f"Rapport : {report_path}")


if __name__ == "__main__":
    main()

