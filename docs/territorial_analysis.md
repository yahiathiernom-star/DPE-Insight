# Analyse territoriale et préparation de la carte

## État des données locales

L’inventaire du dépôt trouve les fichiers ADEME bruts et nettoyés, ainsi que
leurs manifestes et rapport de nettoyage. Aucun fichier de géométrie communal
GeoJSON, Shapefile ou GeoPackage n’est présent sous `data/`. Les sorties
d’intégration INSEE (`dpe_insee_communes_93.csv.gz` et
`dpe_insee_communes_93_indicators.csv.gz`) ainsi que la source INSEE nettoyée
ne sont pas présentes non plus. Le dashboard ne calcule donc aucun indicateur
INSEE et n’affiche pas de carte.

Le projet contient déjà une agrégation ADEME par commune dans
`src/indicators.py`, groupée par libellé de commune. La préparation de
l’intégration dans `src/join_insee_ademe.py` groupe les diagnostics par code
INSEE et harmonise l’ancien code de Pierrefitte-sur-Seine `93059` vers le code
actuel de Saint-Denis `93066`. Le dashboard reprend cette règle existante et
agrège les diagnostics classés A à G par code, après application des filtres
globaux.

## Fichier géographique attendu

Pour activer une carte sans changer les données ADEME, déposer le fichier
communal suivant :

```text
data/geo/communes_93.geojson
```

Le GeoJSON devra être une `FeatureCollection` de géométries `Polygon` ou
`MultiPolygon`, avec une propriété `code_insee` contenant une chaîne de cinq
caractères par commune. Les clés seront normalisées avec la règle déjà utilisée
par l’intégration (`93059` vers `93066`) avant la jointure. Chaque code devra
être unique après cette normalisation et compatible avec `code_insee_ban` dans
les données ADEME. Un nom de commune dans `properties.commune` est facultatif.
Les coordonnées devront être en longitude/latitude WGS84.

Avant de tracer la carte, documenter dans ce fichier ou dans le manifeste de la
géométrie le fournisseur/source du contour et sa licence. Aucune source ni
licence géographique n’est actuellement identifiée dans le dépôt. La jointure
devra vérifier les doublons, les codes sans correspondance des deux côtés et
le nombre de géométries retenues ; une carte ne sera affichée que si ces
contrôles sont satisfaisants.

## Interprétation

Les comptes affichés sont des diagnostics enregistrés, pas des logements
uniques. La part communale F/G utilise comme dénominateur les diagnostics ayant
une classe énergétique exploitable A à G. Elle ne représente pas une mesure
exhaustive de la part de passoires dans le parc immobilier communal.
