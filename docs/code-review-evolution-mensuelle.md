# Code review — éviter une fausse baisse en fin de série

## Le problème

Le mois le plus récent de l’extraction peut être incomplet : les données ne couvrent pas encore tout le mois. Son nombre de diagnostics paraît alors artificiellement bas. Si on le compare directement aux mois précédents, on risque de raconter une fausse baisse.

## L’extrait à présenter

Dans `app/metrics.py`, `monthly_diagnostic_counts` prépare la série mensuelle et conserve le statut du mois incomplet :

```python
def monthly_diagnostic_counts(data: pd.DataFrame) -> pd.DataFrame:
    dated = data.loc[data["date_etablissement_dpe"].notna()].copy()
    if dated.empty:
        return pd.DataFrame(
            columns=["mois", "nombre_diagnostics", "mois_incomplet"]
        )

    dated["mois"] = dated["date_etablissement_dpe"].dt.to_period("M").dt.to_timestamp()
    if "flag_mois_incomplet" in dated.columns:
        incomplete = dated["flag_mois_incomplet"].fillna(False).astype(bool)
    else:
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
```

## Comment le lire

- Les lignes sans date sont écartées, car on ne peut pas les placer dans un mois.
- Les dates sont regroupées par mois et comptées.
- Le code utilise le flag de qualité enregistré lors du nettoyage. Pour un ancien fichier sans ce flag, il marque le mois le plus récent comme incomplet.
- Le résultat garde ce statut avec les comptes : le tableau de bord peut donc signaler le mois concerné sur le graphique au lieu de le présenter comme une baisse comparable aux mois complets.

Le nettoyage crée ce flag en marquant le mois maximal de l’extraction (`src/cleaning.py`, `add_quality_flags`). Dans le graphique, ce mois est affiché avec un marqueur rouge et une légende « Mois incomplet » (`app/dashboard.py`, `_render_temporal_analysis`).

## À dire en review

> « Le dernier mois peut être partiel et donner l’impression que le nombre de diagnostics chute. Je garde cette information dans l’agrégation mensuelle, puis le graphique signale ce mois à part. Ça évite de confondre une extraction incomplète avec une vraie baisse. »

**Point fort à souligner :** les données ne sont pas supprimées ; on conserve le compte et on affiche clairement sa limite d’interprétation.
