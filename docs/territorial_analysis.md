# Analyse territoriale et préparation de la carte

## État des données locales

Les données ADEME brutes et nettoyées sont présentes sous `data/raw/` et
`data/processed/`. Aucun fichier de l’intégration INSEE
(`dpe_insee_communes_93.csv.gz`,
`dpe_insee_communes_93_indicators.csv.gz` ou source INSEE nettoyée) n’est
disponible ; le dashboard ne calcule donc pas d’indicateur INSEE.

Les contours communaux du département 93 sont enregistrés dans
`data/geo/communes_93.geojson`. Ils ont été extraits le 4 décembre 2026 depuis
le WFS de l’IGN, couche `ADMINEXPRESS-COG-CARTO.LATEST:commune`, au format
GeoJSON, avec le filtre `code_insee_du_departement = '93'` et le CRS demandé
`CRS:84` (longitude, latitude). La couche offre des géométries communales
généralisées pour la cartographie thématique et utilise les codes et libellés
du COG annuel. Le fichier contient 39 géométries `MultiPolygon`.

La source est l’IGN, produit ADMIN EXPRESS COG CARTO, sous Licence Ouverte /
Open License Etalab 2.0. L’attribution est « IGN — ADMIN EXPRESS COG CARTO ».
La date, l’édition, le filtre et l’empreinte SHA-256 sont conservés dans
`data/geo/communes_93_manifest.json`. Le fichier local est conservé dans Git
(environ 128 Ko) afin que la jointure et ses tests soient reproductibles sans
accès réseau.

Le projet contient déjà une agrégation ADEME par commune dans
`src/indicators.py`, groupée par libellé de commune. La préparation de
l’intégration dans `src/join_insee_ademe.py` groupe les diagnostics par code
INSEE et harmonise l’ancien code de Pierrefitte-sur-Seine `93059` vers le code
actuel de Saint-Denis `93066`. Le dashboard reprend cette règle existante et
agrège les diagnostics classés A à G par code, après application des filtres
globaux.

## Compatibilité des codes et jointure

Les 40 codes communaux observés dans les données ADEME comprennent à la fois
`93059` et `93066`. Après application de la règle existante `93059` → `93066`,
les indicateurs ADEME comportent 39 codes. Le GeoJSON comporte 39 codes INSEE
uniques. Le contrôle par code exact donne :

- 39 communes associées ;
- 0 code ADEME sans géométrie ;
- 0 géométrie sans indicateur ADEME.

`app/geography.py` fournit `join_commune_indicators_to_geojson` pour joindre
les indicateurs aux propriétés GeoJSON hors du dashboard. La fonction
conserve les codes comme chaînes, applique uniquement le mapping documenté,
rejette les clés mal formées ou dupliquées et renvoie le bilan de
compatibilité. Les différences de code entre sources restent visibles dans ce
bilan ; aucun rapprochement par nom n’est effectué. Les champs préparés sont
le code INSEE, le nom de commune, les diagnostics exploitables, les diagnostics
F/G et la part F/G parmi les diagnostics classés A à G. Cette étape prépare les
données et ne crée pas de carte.

Pour mettre à jour le snapshot, récupérer la couche du seul département 93 avec
le service WFS officiel, puis vérifier le nombre de features, les codes uniques,
les types de géométrie et les différences de jointure avant de remplacer les
fichiers. Exemple de requête (les paramètres sont encodés par curl) :

```bash
curl --fail --location --silent --show-error --get 'https://data.geopf.fr/wfs/ows' \
  --data-urlencode 'SERVICE=WFS' \
  --data-urlencode 'VERSION=2.0.0' \
  --data-urlencode 'REQUEST=GetFeature' \
  --data-urlencode 'TYPENAMES=ADMINEXPRESS-COG-CARTO.LATEST:commune' \
  --data-urlencode 'OUTPUTFORMAT=application/json' \
  --data-urlencode 'SRSNAME=CRS:84' \
  --data-urlencode "CQL_FILTER=code_insee_du_departement='93'" \
  -o data/geo/communes_93.geojson
```

## Interprétation

Les comptes affichés sont des diagnostics enregistrés, pas des logements
uniques. La part communale F/G utilise comme dénominateur les diagnostics ayant
une classe énergétique exploitable A à G. Elle ne représente pas une mesure
exhaustive de la part de passoires dans le parc immobilier communal.
