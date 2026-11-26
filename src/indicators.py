
import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import chi2_contingency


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



# 7. OUTIL STATISTIQUE COMMUN

def test_chi2(df, colonne, min_dpe=30):
    """Teste l'independance entre une variable et les passoires."""

    table = pd.crosstab(
        df[colonne],
        df["passoire"]
    )

    table = table[table.sum(axis=1) >= min_dpe]

    if table.shape[0] < 2 or table.shape[1] < 2:
        return np.nan

    if (table.sum(axis=0) == 0).any():
        return np.nan

    chi2, p, ddl, effectifs = chi2_contingency(table)

    if (effectifs < 5).any():
        print("Attention : effectifs attendus faibles.")

    return p


def afficher_test(p):
    """Affiche et interprete la p-value."""

    if np.isnan(p):
        print("Test statistique non applicable.")

    elif p == 0:
        print("P-value inferieure a la precision numerique.")
        print("Association statistiquement significative.")

    else:
        print(f"P-value : {p:.2e}")

        if p < 0.05:
            print("Association statistiquement significative.")
        else:
            print("Association statistique non demontree.")


# 8. VERIFICATION DES HYPOTHESES



# H1 - Les logements construits avant 1975 sont
# davantage concernes par les passoires thermiques.

def h1(df):
    """Compare les logements avant et depuis 1975."""

    l = logements(df)

    resultats = taux_passoires_par(
        l,
        "avant_1975",
        min_dpe=30
    )

    p = test_chi2(l, "avant_1975")

    return resultats, p


if __name__ == "__main__":
    table, p = h1(df)

    print("\nH1 - Logements construits avant 1975 :")
    print(table.to_string())

    afficher_test(p)


# H2 - Les logements chauffes au fioul ou a
# l'electricite presentent de moins bonnes performances.

def h2(df):
    """Compare les performances selon l'energie de chauffage."""

    l = logements(df)

    resultats = taux_passoires_par(
        l,
        "energie_chauffage",
        min_dpe=30
    )

    p = test_chi2(l, "energie_chauffage")

    return resultats, p


if __name__ == "__main__":
    table, p = h2(df)

    print("\nH2 - Energie de chauffage :")
    print(table.to_string())

    afficher_test(p)


# H3 - Les maisons sont davantage concernees
# par les passoires thermiques que les appartements.

def h3(df):
    """Compare les maisons et les appartements."""

    l = logements(df)

    resultats = taux_passoires_par(
        l,
        "type_batiment",
        min_dpe=30
    )

    p = test_chi2(l, "type_batiment")

    return resultats, p


if __name__ == "__main__":
    table, p = h3(df)

    print("\nH3 - Maisons et appartements :")
    print(table.to_string())

    afficher_test(p)


# H4 - La proportion de passoires thermiques
# diminue depuis juillet 2021.

def h4(df):
    """Mesure la tendance temporelle des passoires."""

    mensuel = indicators_by_month(df)

    taux = (
        mensuel["nombre_passoires"]
        / mensuel["nombre_dpe"] * 100
    )

    # Calcul de la pente de la tendance

    pente = np.polyfit(
        range(len(taux)),
        taux.values,
        1
    )[0]

    # Selection des trois premiers et derniers mois

    debut = mensuel.head(3)
    fin = mensuel.tail(3)

    # Calcul du taux sur les trois premiers mois

    taux_debut = (
        debut["nombre_passoires"].sum()
        / debut["nombre_dpe"].sum() * 100
    )

    # Calcul du taux sur les trois derniers mois

    taux_fin = (
        fin["nombre_passoires"].sum()
        / fin["nombre_dpe"].sum() * 100
    )

    return pd.Series({
        "Pente (points par mois)": round(pente, 3),

        "Taux des 3 premiers mois (%)": round(
            taux_debut, 2
        ),

        "Taux des 3 derniers mois (%)": round(
            taux_fin, 2
        ),

        "Variation (points)": round(
            taux_fin - taux_debut, 2
        )
    })


if __name__ == "__main__":
    print("\nH4 - Evolution des passoires :")
    print(h4(df).to_string())


# 9. ANALYSES CROISEES


def analyse_croisee(df):
    """Analyse simultanement deux variables qualitatives."""

    l = logements(df)

    # Croisement entre anciennete et type de logement

    periode_type = taux_passoires_par(
        l,
        ["periode_construction", "type_batiment"],
        min_dpe=30
    )

    # Croisement entre chauffage et type de logement

    energie_type = taux_passoires_par(
        l,
        ["energie_chauffage", "type_batiment"],
        min_dpe=30
    )

    # Croisement entre anciennete et chauffage

    periode_energie = taux_passoires_par(
        l,
        ["periode_construction", "energie_chauffage"],
        min_dpe=30
    )

    return periode_type, energie_type, periode_energie


if __name__ == "__main__":

    periode_type, energie_type, periode_energie = (
        analyse_croisee(df)
    )

    print("\nAnalyse croisee - Periode et type de logement :")
    print(periode_type.to_string())

    print("\nAnalyse croisee - Energie et type de logement :")
    print(energie_type.to_string())

    print("\nAnalyse croisee - Periode et energie :")
    print(periode_energie.to_string())


# 10. CORRELATIONS


def correlations(df):
    """Calcule les correlations de Spearman."""

    l = logements(df)

    # Exclusion des valeurs signalees comme aberrantes

    l = l[
        (~l["flag_conso_aberrante"])
        & (~l["flag_surface_aberrante"])
    ]

    colonnes = [
        "conso_5_usages_par_m2_ep",
        "emission_ges_5_usages_par_m2",
        "surface_habitable_logement"
    ]

    return l[colonnes].corr(
        method="spearman"
    ).round(2)


if __name__ == "__main__":
    print("\nCorrelations de Spearman :")
    print(correlations(df).to_string())

# 11. CONTROLE DE COHERENCE DES INDICATEURS

def controle_coherence(df):
    """Verifie la coherence des effectifs des indicateurs."""

    l = logements(df)

    analyses = {
        "Q1 - Communes": indicators_by_commune(df),
        "Q2 - Types": indicators_by_building(df),
        "Q3 - Construction": indicators_by_period(df),
        "Q4 - Chauffage": indicators_by_heating(df),
        "Q5 - Evolution": indicators_by_month(df)
    }

    resultats = []

    for nom, table in analyses.items():

        reference = (
            mois_complets(l)
            if nom == "Q5 - Evolution"
            else l
        )

        nombre_dpe = table["nombre_dpe"].sum()
        nombre_passoires = table["nombre_passoires"].sum()

        resultats.append({
            "analyse": nom,
            "nombre_dpe": nombre_dpe,
            "nombre_passoires": nombre_passoires,
            "coherence": (
                nombre_dpe == len(reference)
                and nombre_passoires == reference["passoire"].sum()
            )
        })

    return pd.DataFrame(resultats).set_index("analyse")


if __name__ == "__main__":
    print("\nControle de coherence des indicateurs :")
    print(controle_coherence(df).to_string())


# 12. ANALYSE TEMPORELLE APPROFONDIE

def evolution_annuelle(df):
    """Calcule les effectifs et taux annuels de passoires."""

    l = mois_complets(logements(df))

    return taux_passoires_par(
        l,
        "annee_dpe",
        tri=None
    )


if __name__ == "__main__":
    print("\nEvolution annuelle des passoires :")
    print(evolution_annuelle(df).to_string())


def evolution_par_type(df):
    """Croise l'annee du DPE et le type de logement."""

    l = mois_complets(logements(df))

    return taux_passoires_par(
        l,
        ["annee_dpe", "type_batiment"],
        tri=None
    )


if __name__ == "__main__":
    print("\nEvolution annuelle par type de logement :")
    print(evolution_par_type(df).to_string())


def evolution_par_chauffage(df):
    """Croise l'annee du DPE et l'energie de chauffage."""

    l = mois_complets(logements(df))

    return taux_passoires_par(
        l,
        ["annee_dpe", "energie_chauffage"],
        min_dpe=30,
        tri=None
    )


if __name__ == "__main__":
    print("\nEvolution annuelle par energie de chauffage :")
    print(evolution_par_chauffage(df).to_string())


# ============================================================
# 13. PERIODES REGLEMENTAIRES DU DPE
# ============================================================

def comparaison_reglementaire(df):
    """Compare les taux selon les periodes reglementaires."""

    l = mois_complets(logements(df)).copy()

    dates = l["date_etablissement_dpe"]

    conditions = [
        dates < pd.Timestamp("2024-07-01"),

        (dates >= pd.Timestamp("2024-07-01"))
        & (dates < pd.Timestamp("2026-01-01")),

        dates >= pd.Timestamp("2026-01-01")
    ]

    categories = [
        "1 - Avant juillet 2024",
        "2 - Juillet 2024 a decembre 2025",
        "3 - Depuis janvier 2026"
    ]

    l["periode_reglementaire"] = np.select(
        conditions,
        categories,
        default="Non classe"
    )

    global_resultats = taux_passoires_par(
        l,
        "periode_reglementaire",
        tri=None
    )

    chauffage_resultats = taux_passoires_par(
        l,
        ["periode_reglementaire", "energie_chauffage"],
        min_dpe=30,
        tri=None
    )

    return global_resultats, chauffage_resultats


if __name__ == "__main__":

    global_resultats, chauffage_resultats = (
        comparaison_reglementaire(df)
    )

    print("\nComparaison des periodes reglementaires :")
    print(global_resultats.to_string())

    print("\nPeriodes reglementaires et chauffage :")
    print(chauffage_resultats.to_string())


# 14. IDENTIFICATION DES PRIORITES DE RENOVATION

def priorites_territoriales(df):
    """Identifie les communes prioritaires par volume et taux."""

    table = indicators_by_commune(df)

    par_volume = table.sort_values(
        "nombre_passoires",
        ascending=False
    ).head(10)

    par_taux = table.sort_values(
        "taux_passoires",
        ascending=False
    ).head(10)

    return par_volume, par_taux


if __name__ == "__main__":

    par_volume, par_taux = priorites_territoriales(df)

    print("\nTop 10 des communes par nombre de passoires :")
    print(par_volume.to_string())

    print("\nTop 10 des communes par taux de passoires :")
    print(par_taux.to_string())


def priorites_logements(df):
    """Identifie les profils de logements les plus concernes."""

    l = logements(df)

    profils = taux_passoires_par(
        l,
        [
            "type_batiment",
            "periode_construction",
            "energie_chauffage"
        ],
        min_dpe=30
    )

    par_volume = profils.sort_values(
        "nombre_passoires",
        ascending=False
    ).head(15)

    par_taux = profils.sort_values(
        "taux_passoires",
        ascending=False
    ).head(15)

    return par_volume, par_taux


if __name__ == "__main__":

    par_volume, par_taux = priorites_logements(df)

    print("\nProfils prioritaires par nombre de passoires :")
    print(par_volume.to_string())

    print("\nProfils prioritaires par taux de passoires :")
    print(par_taux.to_string())


# 15. SYNTHESE GENERALE


def synthese_generale(df):
    """Retourne les principaux chiffres cles de l'analyse."""

    l = logements(df)

    nombre_dpe = len(l)
    nombre_passoires = int(l["passoire"].sum())

    return pd.Series({
        "Nombre total de DPE": len(df),
        "Nombre de DPE maisons et appartements": nombre_dpe,
        "Nombre de communes": l["commune"].nunique(),
        "Nombre de passoires": nombre_passoires,
        "Taux de passoires (%)": round(
            nombre_passoires / nombre_dpe * 100, 2
        ),
        "Nombre de maisons": (
            l["type_batiment"] == "maison"
        ).sum(),
        "Nombre d'appartements": (
            l["type_batiment"] == "appartement"
        ).sum()
    })


if __name__ == "__main__":
    print("\nSynthese generale de l'analyse :")
    print(synthese_generale(df).to_string())

    print("\nFin de l'analyse des donnees DPE.")
