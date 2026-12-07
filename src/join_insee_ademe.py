
"""
DPE-Insight
Integration des donnees INSEE et ADEME a l'echelle communale.

Objectifs :
- Preparer les indicateurs INSEE sur les logements.
- Agreger les DPE ADEME par commune.
- Harmoniser le code de Pierrefitte-sur-Seine (93059)
  avec le nouveau code de Saint-Denis (93066).
- Effectuer une jointure entre les deux sources.
- Generer un rapport de controle qualite.

Les donnees brutes et traitees restent dans data/ et ne doivent
pas etre versionnees dans Git.
"""

import json
from pathlib import Path

import pandas as pd



INSEE_INPUT = Path(
    "data/processed/insee/logements_93_2023_clean.csv.gz"
)

ADEME_INPUT = Path(
    "data/processed/dpe_93_clean.csv.gz"
)

OUTPUT = Path(
    "data/processed/dpe_insee_communes_93.csv.gz"
)

REPORT = Path(
    "data/processed/dpe_insee_communes_93_report.json"
)

DIMENSIONS = [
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

# Ancien code de Pierrefitte-sur-Seine vers le nouveau
# code de Saint-Denis depuis la fusion communale.
COMMUNE_CODE_MAPPING = {
    "93059": "93066"
}




def check_input_files():
    """Verifie la presence des fichiers necessaires."""

    missing_files = [
        str(path)
        for path in [INSEE_INPUT, ADEME_INPUT]
        if not path.exists()
    ]

    if missing_files:
        raise FileNotFoundError(
            "Fichiers introuvables :\n"
            + "\n".join(missing_files)
        )


def normalize_code(value):
    """Normalise un code commune sur cinq caracteres."""

    if pd.isna(value):
        return None

    value = str(value).strip()

    if value.endswith(".0"):
        value = value[:-2]

    return value.zfill(5)


# ============================================================
# 3. PREPARATION DES DONNEES INSEE
# ============================================================

def extract_insee_total(df):
    """
    Extrait le nombre total de logements par commune.

    Toutes les dimensions doivent etre au niveau total (_T).
    """

    mask = (
        (df["RP_MEASURE"] == "DWELLINGS")
        & (df[DIMENSIONS] == "_T").all(axis=1)
    )

    result = df.loc[
        mask,
        ["code_insee", "OBS_VALUE_NIVEAU"]
    ].copy()

    result = result.rename(
        columns={
            "OBS_VALUE_NIVEAU": "insee_total_logements"
        }
    )

    if result["code_insee"].duplicated().any():
        raise ValueError(
            "Doublons detectes dans les totaux INSEE."
        )

    return result


def extract_insee_ocs(df):
    """
    Extrait la repartition des logements par type d'occupation.

    Les autres dimensions restent au niveau total (_T).
    """

    other_dimensions = [
        col for col in DIMENSIONS if col != "OCS"
    ]

    mask = (
        (df["RP_MEASURE"] == "DWELLINGS")
        & (df[other_dimensions] == "_T").all(axis=1)
        & (df["OCS"] != "_T")
    )

    subset = df.loc[mask].copy()

    if subset.empty:
        raise ValueError(
            "Aucune donnee INSEE trouvee pour la dimension OCS."
        )

    pivot = subset.pivot(
        index="code_insee",
        columns="OCS",
        values="OBS_VALUE_NIVEAU"
    )

    pivot.columns = [
        f"insee_ocs_{str(col).lower()}"
        for col in pivot.columns
    ]

    return pivot.reset_index()


def extract_insee_build_end(df):
    """
    Extrait les logements par periode de construction.

    Perimetre :
    - RP_MEASURE = DWELLINGS
    - OCS = DW_MAIN (residences principales)
    - Toutes les autres dimensions = _T

    Important :
    BUILD_END = Y_LT2021 est un total agregé.
    Il ne faut pas l'additionner aux periodes detaillees.
    """

    other_dimensions = [
        col
        for col in DIMENSIONS
        if col not in ["BUILD_END", "OCS"]
    ]

    mask = (
        (df["RP_MEASURE"] == "DWELLINGS")
        & (df["OCS"] == "DW_MAIN")
        & (df[other_dimensions] == "_T").all(axis=1)
        & (df["BUILD_END"] != "_T")
    )

    subset = df.loc[mask].copy()

    if subset.empty:
        raise ValueError(
            "Aucune donnee INSEE trouvee pour BUILD_END "
            "avec le perimetre des residences principales."
        )

    # Une seule observation par commune et periode est attendue.
    if subset.duplicated(
        subset=["code_insee", "BUILD_END"]
    ).any():
        raise ValueError(
            "Doublons detectes dans la repartition BUILD_END."
        )

    pivot = subset.pivot(
        index="code_insee",
        columns="BUILD_END",
        values="OBS_VALUE_NIVEAU"
    )

    pivot.columns = [
        f"insee_build_end_{str(col).lower()}"
        for col in pivot.columns
    ]

    return pivot.reset_index()


def prepare_insee():
    """Prepare les indicateurs INSEE par commune."""

    print("\n[1/4] Preparation des donnees INSEE...")

    df = pd.read_csv(
        INSEE_INPUT,
        dtype={"code_insee": str}
    )

    df["code_insee"] = df["code_insee"].apply(
        normalize_code
    )

    # Indicateur total de logements.
    totals = extract_insee_total(df)

    # Repartition par type d'occupation.
    ocs = extract_insee_ocs(df)

    # Repartition par periode de construction.
    build_end = extract_insee_build_end(df)

    # Assemblage des indicateurs INSEE.
    result = totals.merge(
        ocs,
        on="code_insee",
        how="left",
        validate="one_to_one"
    )

    result = result.merge(
        build_end,
        on="code_insee",
        how="left",
        validate="one_to_one"
    )

    if result["code_insee"].duplicated().any():
        raise ValueError(
            "Doublons detectes dans la table INSEE finale."
        )

    print(f"Communes INSEE : {len(result)}")
    print(
        "Colonnes de periodes de construction :",
        len([
            col for col in result.columns
            if col.startswith("insee_build_end_")
        ])
    )

    return result




def prepare_ademe():
    """
    Agrege les DPE par commune.

    Les DPE F et G sont identifies a partir de etiquette_dpe.
    """

    print("\n[2/4] Preparation des donnees ADEME...")

    df = pd.read_csv(
        ADEME_INPUT,
        dtype={"code_insee_ban": str}
    )

    required_columns = [
        "code_insee_ban",
        "etiquette_dpe"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Colonnes ADEME manquantes : "
            + ", ".join(missing_columns)
        )

    df["code_insee"] = df["code_insee_ban"].apply(
        normalize_code
    )

    # Conservation des communes du departement 93.
    df = df[
        df["code_insee"].str.match(
            r"^93\d{3}$",
            na=False
        )
    ].copy()

    # Harmonisation du code communal.
    df["code_insee"] = df["code_insee"].replace(
        COMMUNE_CODE_MAPPING
    )

    # Identification des passoires energetiques.
    df["etiquette_dpe"] = (
        df["etiquette_dpe"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    df["passoire"] = df["etiquette_dpe"].isin(
        ["F", "G"]
    )

    # Agregation par commune.
    result = (
        df.groupby("code_insee", as_index=False)
        .agg(
            nombre_dpe=("code_insee", "size"),
            nombre_passoires=("passoire", "sum"),
            nombre_F=(
                "etiquette_dpe",
                lambda x: (x == "F").sum()
            ),
            nombre_G=(
                "etiquette_dpe",
                lambda x: (x == "G").sum()
            )
        )
    )

    result["part_passoires_pct"] = (
        result["nombre_passoires"]
        / result["nombre_dpe"]
        * 100
    ).round(2)

    if result["code_insee"].duplicated().any():
        raise ValueError(
            "Doublons detectes dans l'agregation ADEME."
        )

    print(f"Communes ADEME : {len(result)}")
    print(f"Nombre de DPE : {result['nombre_dpe'].sum()}")
    print(
        "Nombre de passoires :",
        result["nombre_passoires"].sum()
    )

    return result




def join_datasets(insee, ademe):
    """Effectue la jointure communale entre les deux sources."""

    print("\n[3/4] Jointure INSEE - ADEME...")

    communes_ademe_absentes_insee = sorted(
        set(ademe["code_insee"]) - set(insee["code_insee"])
    )

    result = insee.merge(
        ademe,
        on="code_insee",
        how="left",
        validate="one_to_one",
        indicator=True
    )

    # Communes sans DPE : on conserve la commune et on met 0.
    ademe_columns = [
        "nombre_dpe",
        "nombre_passoires",
        "nombre_F",
        "nombre_G",
        "part_passoires_pct"
    ]

    result[ademe_columns] = result[ademe_columns].fillna(0)

    communes_sans_dpe = (
        result.loc[
            result["_merge"] == "left_only",
            "code_insee"
        ].tolist()
    )

    result = result.drop(columns="_merge")

    # Verification des indicateurs.
    if not (
        result["nombre_F"] + result["nombre_G"]
        == result["nombre_passoires"]
    ).all():
        raise ValueError(
            "Incoherence : F + G ne correspond pas "
            "au nombre de passoires."
        )

    if result["code_insee"].duplicated().any():
        raise ValueError(
            "Doublons detectes apres la jointure."
        )

    print(f"Communes finales : {len(result)}")
    print(f"Communes sans DPE : {communes_sans_dpe}")
    print(
        "Communes ADEME absentes d'INSEE :",
        communes_ademe_absentes_insee,
    )

    return result, communes_sans_dpe, communes_ademe_absentes_insee



def generate_report(
    insee,
    ademe,
    result,
    communes_sans_dpe,
    communes_ademe_absentes_insee,
):
    """Genere un rapport JSON de validation de la jointure."""

    print("\n[4/4] Generation du rapport de controle...")

    report = {
        "projet": "DPE-Insight",
        "perimetre": "Seine-Saint-Denis (93)",
        "sources": {
            "insee": str(INSEE_INPUT),
            "ademe": str(ADEME_INPUT)
        },
        "jointure": {
            "type": "left",
            "cle": "code_insee",
            "mapping_communal": COMMUNE_CODE_MAPPING,
            "communes_insee": int(len(insee)),
            "communes_ademe": int(len(ademe)),
            "communes_finales": int(len(result)),
            "communes_sans_dpe": communes_sans_dpe,
            "communes_ademe_absentes_insee": (
                communes_ademe_absentes_insee
            ),
        },
        "indicateurs": {
            "nombre_dpe_total": int(
                result["nombre_dpe"].sum()
            ),
            "nombre_passoires_total": int(
                result["nombre_passoires"].sum()
            ),
            "nombre_F_total": int(
                result["nombre_F"].sum()
            ),
            "nombre_G_total": int(
                result["nombre_G"].sum()
            ),
            "part_passoires_globale_pct": round(
                result["nombre_passoires"].sum()
                / result["nombre_dpe"].sum()
                * 100,
                2
            ) if result["nombre_dpe"].sum() > 0 else 0
        },
        "controle_qualite": {
            "doublons_communes": int(
                result["code_insee"].duplicated().sum()
            ),
            "39_communes_attendues": len(result) == 39,
            "toutes_les_communes_ont_un_dpe": (
                len(communes_sans_dpe) == 0
            ),
            "toutes_les_communes_ademe_correspondent_a_insee": (
                len(communes_ademe_absentes_insee) == 0
            ),
            "coherence_F_G": bool(
                (
                    result["nombre_F"] + result["nombre_G"]
                    == result["nombre_passoires"]
                ).all()
            )
        },
        "colonnes_resultat": result.columns.tolist()
    }

    REPORT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(REPORT, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    return report




def main():

    print("=" * 60)
    print("DPE-INSIGHT - JOINTURE INSEE / ADEME")
    print("=" * 60)

    check_input_files()

    # Preparation des deux sources.
    insee = prepare_insee()
    ademe = prepare_ademe()

    # Jointure.
    (
        result,
        communes_sans_dpe,
        communes_ademe_absentes_insee,
    ) = join_datasets(
        insee,
        ademe
    )

    # Export du fichier final.
    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    result.to_csv(
        OUTPUT,
        index=False,
        compression="gzip"
    )

    # Rapport de controle.
    report = generate_report(
        insee,
        ademe,
        result,
        communes_sans_dpe,
        communes_ademe_absentes_insee,
    )

    print("\n" + "=" * 60)
    print("JOINTURE TERMINEE")
    print("=" * 60)

    print(f"\nFichier final : {OUTPUT}")
    print(f"Rapport JSON : {REPORT}")

    print("\nBILAN :")
    print(
        f"Communes : {report['jointure']['communes_finales']}"
    )
    print(
        f"DPE : {report['indicateurs']['nombre_dpe_total']}"
    )
    print(
        "Passoires F/G :",
        report["indicateurs"]["nombre_passoires_total"]
    )
    print(
        "Part globale F/G :",
        report["indicateurs"]["part_passoires_globale_pct"],
        "%"
    )

    print("\nCONTROLE QUALITE :")
    for key, value in report["controle_qualite"].items():
        print(f"- {key} : {value}")

    print("\nColonnes de construction :")
    for col in result.columns:
        if col.startswith("insee_build_end_"):
            print(f"- {col}")

    print("\nApercu du resultat :")
    print(result.head().to_string(index=False))


if __name__ == "__main__":
    main()
