
"""
DPE-Insight
Ajout des noms des communes au fichier d'indicateurs INSEE-ADEME.

Règle géographique :
    93059 (Pierrefitte-sur-Seine) -> 93066 (Saint-Denis)

Entrées :
    data/processed/dpe_93_clean.csv.gz
    data/processed/dpe_insee_communes_93_indicators.csv.gz

Sortie :
    data/processed/dpe_insee_communes_93_indicators_named.csv.gz
"""

from pathlib import Path
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

ADEME_PATH = ROOT / "data" / "processed" / "dpe_93_clean.csv.gz"

INDICATORS_PATH = (
    ROOT / "data" / "processed"
    / "dpe_insee_communes_93_indicators.csv.gz"
)

OUTPUT_PATH = (
    ROOT / "data" / "processed"
    / "dpe_insee_communes_93_indicators_named.csv.gz"
)

# Fusion communale déjà appliquée dans la jointure INSEE-ADEME.
CODE_MAPPING = {
    "93059": "93066",
}

# Nom retenu pour la commune regroupée.
MERGED_COMMUNE_NAMES = {
    "93066": "Saint-Denis (incl. Pierrefitte-sur-Seine)",
}


def load_commune_names():
    if not ADEME_PATH.exists():
        raise FileNotFoundError(
            f"Fichier ADEME introuvable : {ADEME_PATH}"
        )

    ademe = pd.read_csv(
        ADEME_PATH,
        usecols=["code_insee_ban", "commune"],
        dtype={
            "code_insee_ban": "string",
            "commune": "string",
        },
    )

    ademe = ademe.dropna(
        subset=["code_insee_ban", "commune"]
    ).copy()

    ademe["code_insee_ban"] = (
        ademe["code_insee_ban"].str.strip()
    )

    ademe["commune"] = ademe["commune"].str.strip()

    # Harmonisation de Pierrefitte-sur-Seine.
    ademe["code_insee"] = (
        ademe["code_insee_ban"]
        .replace(CODE_MAPPING)
    )

    # Récupération des noms distincts par code harmonisé.
    names = (
        ademe.groupby("code_insee")["commune"]
        .agg(lambda values: sorted(set(values)))
        .reset_index()
    )

    # Vérification des noms multiples inattendus.
    unexpected = names[
        names["commune"].apply(
            lambda values: len(values) > 1
        )
        & ~names["code_insee"].isin(
            MERGED_COMMUNE_NAMES
        )
    ]

    if not unexpected.empty:
        raise ValueError(
            "Plusieurs noms inattendus pour certains codes :\n"
            + unexpected.to_string(index=False)
        )

    names["nom_commune"] = names.apply(
        lambda row: MERGED_COMMUNE_NAMES.get(
            row["code_insee"],
            row["commune"][0],
        ),
        axis=1,
    )

    return names[["code_insee", "nom_commune"]]


def main():
    print("=" * 65)
    print("AJOUT DES NOMS DES COMMUNES")
    print("=" * 65)

    if not INDICATORS_PATH.exists():
        raise FileNotFoundError(
            f"Fichier d'indicateurs introuvable : "
            f"{INDICATORS_PATH}"
        )

    indicators = pd.read_csv(
        INDICATORS_PATH,
        dtype={"code_insee": "string"},
    )

    indicators["code_insee"] = (
        indicators["code_insee"].str.strip()
    )

    names = load_commune_names()

    print("\n1. CONTRÔLE DES NOMS")
    print("-" * 65)
    print(f"Codes communaux avec un nom : {len(names)}")
    print(f"Communes dans les indicateurs : {len(indicators)}")

    if names["code_insee"].duplicated().any():
        raise ValueError(
            "Un code INSEE apparaît plusieurs fois dans les noms."
        )

    if indicators["code_insee"].duplicated().any():
        raise ValueError(
            "Un code INSEE apparaît plusieurs fois dans les indicateurs."
        )

    result = indicators.merge(
        names,
        on="code_insee",
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    missing_names = result[
        result["_merge"] != "both"
    ]

    if not missing_names.empty:
        raise ValueError(
            "Des communes n'ont pas de nom :\n"
            + missing_names[
                ["code_insee", "_merge"]
            ].to_string(index=False)
        )

    result = result.drop(columns="_merge")

    if len(result) != 39:
        raise ValueError(
            f"39 communes attendues, {len(result)} obtenues."
        )

    result = result[
        ["code_insee", "nom_commune"]
        + [
            column for column in result.columns
            if column not in ["code_insee", "nom_commune"]
        ]
    ]

    result = result.sort_values(
        "nom_commune"
    ).reset_index(drop=True)

    result.to_csv(
        OUTPUT_PATH,
        index=False,
        compression="gzip",
    )

    print("\n2. TABLE DES 39 COMMUNES")
    print("-" * 65)
    print(
        result[["code_insee", "nom_commune"]]
        .to_string(index=False)
    )

    print("\n3. VÉRIFICATIONS")
    print("-" * 65)
    print(f"Nombre de lignes : {len(result)}")
    print(
        "Codes INSEE uniques : "
        f"{result['code_insee'].nunique()}"
    )
    print(
        "Noms manquants : "
        f"{result['nom_commune'].isna().sum()}"
    )

    print("\n4. EXPORT")
    print("-" * 65)
    print(f"Fichier créé : {OUTPUT_PATH}")
    print("\nTraitement terminé avec succès.")


if __name__ == "__main__":
    main()
