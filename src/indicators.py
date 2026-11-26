
import pandas as pd
from pathlib import Path


# 1. CHARGEMENT ET EXPLORATION DES DONNEES


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "dpe_93_clean.csv.gz"


def load_data():
    """Charge les donnees nettoyees."""

    return pd.read_csv(
        DATA_PATH,
        dtype={
            "numero_dpe": str,
            "code_insee_ban": str,
            "code_departement_ban": str
        },
        parse_dates=["date_etablissement_dpe"]
    )


if __name__ == "__main__":
    df = load_data()

    print("\nDimensions du jeu de donnees :")
    print(df.shape)

    print("\nLes cinq premieres lignes :")
    print(df.head())

    print("\nListe des colonnes :")
    print(df.columns.tolist())

    print("\nTypes des variables :")
    print(df.dtypes)

    print("\nPeriode couverte :")
    print(df["date_etablissement_dpe"].min())
    print(df["date_etablissement_dpe"].max())


# 2. OUTILS COMMUNS (TOOLS)

def logements(df):
    """Selectionne uniquement les maisons et appartements."""

    return df[
        df["type_batiment"].isin(["maison", "appartement"])
    ]


def mois_complets(df):
    """Exclut les diagnostics du dernier mois incomplet."""

    return df[~df["flag_mois_incomplet"]]


def taux_passoires_par(
    df,
    colonne,
    min_dpe=1,
    tri="taux_passoires"
):
    """Calcule les effectifs et taux de passoires par groupe."""

    resultats = df.groupby(colonne).agg(
        nombre_dpe=("numero_dpe", "count"),
        nombre_passoires=("passoire", "sum")
    )

    resultats["taux_passoires"] = (
        resultats["nombre_passoires"]
        / resultats["nombre_dpe"] * 100
    ).round(2)

    resultats = resultats[
        resultats["nombre_dpe"] >= min_dpe
    ]

    if tri is None:
        return resultats.sort_index()

    return resultats.sort_values(
        tri, ascending=False
    )


# 3. QUALITE DES DONNEES


def qualite_donnees(df):
    """Analyse les valeurs manquantes et les cardinalites."""

    resultats = pd.DataFrame({
        "nombre_manquants": df.isna().sum(),
        "pct_manquants": (
            df.isna().mean() * 100
        ).round(4),
        "cardinalite": df.nunique(),
        "type": df.dtypes.astype(str)
    })

    return resultats.sort_values(
        "pct_manquants", ascending=False
    )


if __name__ == "__main__":
    print("\nQualite des donnees :")
    print(qualite_donnees(df).to_string())


 
# 4. STATISTIQUES DESCRIPTIVES

def descriptive_statistics(df):
    """Calcule les statistiques des variables quantitatives."""

    consommation = df.loc[
        ~df["flag_conso_aberrante"],
        "conso_5_usages_par_m2_ep"
    ]

    emissions = df["emission_ges_5_usages_par_m2"]

    l = logements(df)

    surface = l.loc[
        ~l["flag_surface_aberrante"],
        "surface_habitable_logement"
    ]

    statistiques = pd.DataFrame({
        "Consommation": consommation.describe(),
        "Emissions": emissions.describe(),
        "Surface": surface.describe()
    })

    return statistiques.round(2)


if __name__ == "__main__":
    print("\nStatistiques descriptives :")
    print(descriptive_statistics(df))



# 5. ANALYSE DES VALEURS EXTREMES


def extreme_values(df):
    """Identifie les dix emissions de GES les plus elevees."""

    return df.nlargest(
        10, "emission_ges_5_usages_par_m2"
    )[
        [
            "numero_dpe",
            "commune",
            "type_batiment",
            "etiquette_dpe",
            "emission_ges_5_usages_par_m2",
            "conso_5_usages_par_m2_ep"
        ]
    ]


if __name__ == "__main__":
    print("\nAnalyse des valeurs extremes :")
    print(extreme_values(df).to_string(index=False))



# 6. QUESTIONS METIER

# Q1 - Ou se concentrent les passoires thermiques
# dans le departement ?

def indicators_by_commune(df):
    """Calcule le nombre et le taux de passoires par commune."""

    return taux_passoires_par(
        logements(df),
        "commune",
        tri="nombre_passoires"
    )


if __name__ == "__main__":
    print("\nQ1 - Concentration des passoires thermiques :")
    print(indicators_by_commune(df).to_string())


# Q2 - Quels types de logements sont les plus
# concernes par les classes energetiques F et G ?

def indicators_by_building(df):
    """Compare les maisons et les appartements."""

    return taux_passoires_par(
        logements(df),
        "type_batiment"
    )


if __name__ == "__main__":
    print("\nQ2 - Passoires par type de logement :")
    print(indicators_by_building(df).to_string())


# Q3 - Les logements les plus anciens sont-ils
# davantage concernes par les passoires thermiques ?

def indicators_by_period(df):
    """Calcule les taux par periode de construction."""

    return taux_passoires_par(
        logements(df),
        "periode_construction"
    )


if __name__ == "__main__":
    print("\nQ3 - Passoires par periode de construction :")
    print(indicators_by_period(df).to_string())


# Q4 - Quels systemes de chauffage sont associes
# aux plus mauvaises performances energetiques ?

def indicators_by_heating(df):
    """Calcule les taux par energie de chauffage."""

    return taux_passoires_par(
        logements(df),
        "energie_chauffage"
    )


if __name__ == "__main__":
    print("\nQ4 - Passoires par energie de chauffage :")
    print(indicators_by_heating(df).to_string())


# Q5 - Comment le nombre de diagnostics et la
# repartition des classes energetiques ont-ils
# evolue depuis juillet 2021 ?


# Partie 1 - Evolution mensuelle des diagnostics

def indicators_by_month(df):
    """Calcule le nombre et le taux mensuel de passoires."""

    l = mois_complets(logements(df))

    return taux_passoires_par(
        l,
        "mois",
        tri=None
    )


if __name__ == "__main__":
    print("\nQ5 - Evolution mensuelle des DPE :")
    print(indicators_by_month(df).to_string())


# Partie 2 - Evolution des classes energetiques A a G

def energy_classes_by_month(df):
    """Calcule la repartition mensuelle des classes A a G."""

    l = mois_complets(logements(df))

    resultats = pd.crosstab(
        l["mois"],
        l["etiquette_dpe"],
        normalize="index"
    ) * 100

    return resultats.round(2).sort_index()


if __name__ == "__main__":
    print("\nQ5 - Repartition des classes energetiques (%) :")
    print(energy_classes_by_month(df).to_string())
