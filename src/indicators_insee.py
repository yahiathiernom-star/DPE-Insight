
"""
DPE-Insight
Analyse croisée des données INSEE et ADEME
Département : Seine-Saint-Denis (93)

Entrée :
    data/processed/dpe_insee_communes_93.csv.gz

Sorties :
    data/processed/dpe_insee_communes_93_indicators.csv.gz
    data/processed/dpe_insee_communes_93_indicators_report.json

Indicateur ajouté :
    Nombre de DPE enregistrés pour 100 résidences principales.

Attention :
    Cet indicateur ne représente pas un taux de logements
    diagnostiqués. Plusieurs DPE peuvent concerner un même logement.
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    ROOT / "data" / "processed" / "dpe_insee_communes_93.csv.gz"
)

OUTPUT_PATH = (
    ROOT / "data" / "processed"
    / "dpe_insee_communes_93_indicators.csv.gz"
)

REPORT_PATH = (
    ROOT / "data" / "processed"
    / "dpe_insee_communes_93_indicators_report.json"
)

PERIOD_COLUMNS = {
    "avant_1919": "insee_build_end_y_lt1919",
    "1919_1945": "insee_build_end_y1919t1945",
    "1946_1970": "insee_build_end_y1946t1970",
    "1971_1990": "insee_build_end_y1971t1990",
    "1991_2005": "insee_build_end_y1991t2005",
    "2006_et_plus": "insee_build_end_y2006taaaa",
}


def load_data():
    """Charge et vérifie les données communales."""

    if not INPUT_PATH.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {INPUT_PATH}"
        )

    df = pd.read_csv(
        INPUT_PATH,
        dtype={"code_insee": "string"}
    )

    required_columns = [
        "code_insee",
        "insee_total_logements",
        "insee_ocs_dw_main",
        "insee_ocs_dw_sec_dw_occ",
        "insee_ocs_dw_vac",
        "insee_build_end_y_lt2021",
        "nombre_dpe",
        "nombre_passoires",
        "nombre_F",
        "nombre_G",
        "part_passoires_pct",
        *PERIOD_COLUMNS.values(),
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Colonnes manquantes : {missing_columns}"
        )

    if df["code_insee"].duplicated().any():
        raise ValueError(
            "Des communes sont présentes plusieurs fois."
        )

    numeric_columns = [
        col for col in required_columns
        if col != "code_insee"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    if df[numeric_columns].isna().any().any():
        raise ValueError(
            "Des valeurs manquantes ou non numériques "
            "sont présentes dans les données."
        )

    if len(df) != 39:
        raise ValueError(
            f"39 communes attendues, {len(df)} trouvées."
        )

    if (df["insee_ocs_dw_main"] < 0).any():
        raise ValueError(
            "Des valeurs négatives sont présentes "
            "dans les résidences principales."
        )

    return df


def calculate_insee_indicators(df):
    """Calcule les indicateurs communaux."""

    result = df.copy()


    detail_columns = list(PERIOD_COLUMNS.values())

    result["total_logements_periodes_detaillees"] = (
        result[detail_columns].sum(axis=1)
    )

    result["ecart_periodes_insee"] = (
        result["total_logements_periodes_detaillees"]
        - result["insee_build_end_y_lt2021"]
    )

    # Logements construits avant 1971.
    old_columns = [
        "insee_build_end_y_lt1919",
        "insee_build_end_y1919t1945",
        "insee_build_end_y1946t1970",
    ]

    result["logements_avant_1971"] = (
        result[old_columns].sum(axis=1)
    )

    denominator = result[
        "total_logements_periodes_detaillees"
    ].replace(0, np.nan)

    result["part_logements_avant_1971_pct"] = (
        result["logements_avant_1971"]
        / denominator * 100
    )

    # Part de chaque période de construction.
    for period_name, column in PERIOD_COLUMNS.items():
        result[f"part_{period_name}_pct"] = (
            result[column] / denominator * 100
        )

    total = result["insee_total_logements"].replace(
        0, np.nan
    )

    result["part_residences_principales_pct"] = (
        result["insee_ocs_dw_main"] / total * 100
    )

    result["part_residences_secondaires_pct"] = (
        result["insee_ocs_dw_sec_dw_occ"] / total * 100
    )

    result["part_logements_vacants_pct"] = (
        result["insee_ocs_dw_vac"] / total * 100
    )

 

    residences_principales = result[
        "insee_ocs_dw_main"
    ].replace(0, np.nan)

    result[
        "nombre_dpe_pour_100_residences_principales"
    ] = (
        result["nombre_dpe"]
        / residences_principales
        * 100
    )

    

    result["controle_passoires_F_G"] = (
        result["nombre_F"] + result["nombre_G"]
        == result["nombre_passoires"]
    )

    return result


def calculate_correlations(df):
    """Calcule les corrélations de Spearman."""

    correlations = []

    variables = {
        "Part des logements construits avant 1971":
            "part_logements_avant_1971_pct",

        "Part des logements construits avant 1919":
            "part_avant_1919_pct",

        "Part des logements construits entre 1919 et 1945":
            "part_1919_1945_pct",

        "Part des logements construits entre 1946 et 1970":
            "part_1946_1970_pct",

        "Part des logements construits entre 1971 et 1990":
            "part_1971_1990_pct",

        "Part des logements construits entre 1991 et 2005":
            "part_1991_2005_pct",

        "Part des logements construits depuis 2006":
            "part_2006_et_plus_pct",

        "Part des résidences principales":
            "part_residences_principales_pct",

        "Part des logements vacants":
            "part_logements_vacants_pct",
    }

    for label, column in variables.items():

        valid = df[
            [column, "part_passoires_pct"]
        ].dropna()

        if (
            len(valid) < 3
            or valid[column].nunique() < 2
            or valid["part_passoires_pct"].nunique() < 2
        ):
            rho = None
            p_value = None

        else:
            statistic = spearmanr(
                valid[column],
                valid["part_passoires_pct"]
            )

            rho = float(statistic.statistic)
            p_value = float(statistic.pvalue)

        correlations.append({
            "indicateur": label,
            "variable": column,
            "correlation_spearman": rho,
            "p_value": p_value,
            "nombre_communes": int(len(valid)),
        })

    return correlations


def main():

    print("=" * 65)
    print("DPE-INSIGHT - ANALYSE CROISÉE INSEE / ADEME")
    print("=" * 65)

    df = load_data()

    print("\n1. CHARGEMENT")
    print("-" * 65)
    print(f"Nombre de communes : {len(df)}")
    print(f"Nombre de colonnes initiales : {len(df.columns)}")

    result = calculate_insee_indicators(df)

    print("\n2. CONTRÔLE DES PÉRIODES DE CONSTRUCTION")
    print("-" * 65)

    max_difference = result[
        "ecart_periodes_insee"
    ].abs().max()

    print(
        "Écart maximum entre périodes détaillées "
        f"et total INSEE : {max_difference:.8f}"
    )

    print(
        "Communes avec un écart supérieur à 0.01 : "
        f"{(result['ecart_periodes_insee'].abs() > 0.01).sum()}"
    )

    print("\n3. INDICATEURS PAR COMMUNE")
    print("-" * 65)

    display_columns = [
        "code_insee",
        "part_logements_avant_1971_pct",
        "part_residences_principales_pct",
        "part_logements_vacants_pct",
        "nombre_dpe",
        "nombre_dpe_pour_100_residences_principales",
        "nombre_passoires",
        "part_passoires_pct",
    ]

    print(
        result[display_columns]
        .sort_values(
            "part_passoires_pct",
            ascending=False
        )
        .round(2)
        .to_string(index=False)
    )

    print("\n4. LES 10 COMMUNES AVEC LE PLUS DE PASSOIRES")
    print("-" * 65)

    top = result.nlargest(
        10, "part_passoires_pct"
    )

    print(
        top[
            [
                "code_insee",
                "part_logements_avant_1971_pct",
                "part_passoires_pct",
            ]
        ].round(2).to_string(index=False)
    )

    print("\n5. CORRÉLATIONS DE SPEARMAN")
    print("-" * 65)

    correlations = calculate_correlations(result)

    for item in correlations:

        print(f"\n{item['indicateur']}")

        if item["correlation_spearman"] is None:
            print("Corrélation impossible à calculer.")

        else:
            print(
                "Coefficient rho : "
                f"{item['correlation_spearman']:.4f}"
            )

            print(
                "P-value : "
                f"{item['p_value']:.6g}"
            )

  

    total_dpe = result["nombre_dpe"].sum()

    total_residences_principales = result[
        "insee_ocs_dw_main"
    ].sum()

    if total_residences_principales > 0:
        rapport_global_dpe_rp = (
            total_dpe
            / total_residences_principales
            * 100
        )
    else:
        rapport_global_dpe_rp = None

    print("\n6. RAPPORT DPE / RÉSIDENCES PRINCIPALES")
    print("-" * 65)

    print(f"Nombre total de DPE : {total_dpe:.0f}")
    print(
        "Nombre total de résidences principales : "
        f"{total_residences_principales:.2f}"
    )

    if rapport_global_dpe_rp is not None:
        print(
            "Nombre de DPE pour 100 résidences principales : "
            f"{rapport_global_dpe_rp:.2f}"
        )

   

    result.to_csv(
        OUTPUT_PATH,
        index=False,
        compression="gzip"
    )

    # Rapport de qualité et résultats statistiques.
    report = {
        "projet": "DPE-Insight",
        "departement": "Seine-Saint-Denis (93)",
        "nombre_communes": int(len(result)),

        "nombre_dpe": int(total_dpe),

        "nombre_residences_principales": round(
            float(total_residences_principales), 2
        ),

        "nombre_dpe_pour_100_residences_principales": (
            round(float(rapport_global_dpe_rp), 2)
            if rapport_global_dpe_rp is not None
            else None
        ),

        "nombre_passoires": int(
            result["nombre_passoires"].sum()
        ),

        "part_passoires_globale_pct": round(
            result["nombre_passoires"].sum()
            / total_dpe * 100,
            2
        ) if total_dpe > 0 else 0,

        "ecart_max_periodes_insee": float(
            max_difference
        ),

        "communes_ecart_superieur_001": int(
            (
                result["ecart_periodes_insee"].abs()
                > 0.01
            ).sum()
        ),

        "coherence_passoires_F_G": bool(
            result["controle_passoires_F_G"].all()
        ),

        "correlations_spearman": correlations,

        "interpretation": (
            "Les corrélations décrivent des associations "
            "entre indicateurs communaux. Elles ne "
            "démontrent pas de causalité. Le taux de "
            "passoires est calculé parmi les DPE "
            "enregistrés, et non parmi tous les logements. "
            "Le rapport DPE / résidences principales "
            "correspond au nombre de DPE enregistrés pour "
            "100 résidences principales. Il ne représente "
            "pas un taux de logements diagnostiqués, car "
            "plusieurs DPE peuvent concerner un même logement."
        ),
    }

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print("\n7. EXPORTS")
    print("-" * 65)
    print(f"Fichier enrichi : {OUTPUT_PATH}")
    print(f"Rapport JSON : {REPORT_PATH}")

    print("\nAnalyse terminée avec succès.")


if __name__ == "__main__":
    main()
