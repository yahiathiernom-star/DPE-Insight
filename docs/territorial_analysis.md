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
les indicateurs aux propriétés GeoJSON par code INSEE exact. La fonction
conserve les codes comme chaînes, applique uniquement le mapping documenté,
rejette les clés mal formées ou dupliquées et renvoie le bilan de
compatibilité. Aucun rapprochement par nom n’est effectué. Les propriétés
préparées comprennent le code, le nom, les diagnostics classables A–G, les
diagnostics F/G et la part F/G parmi les diagnostics A–G.

## Carte communale

`app/map_visualization.py` construit la carte choroplèthe Plotly à partir du
GeoJSON joint. Les 39 géométries restent visibles à chaque sélection. La
couleur représente le nombre de diagnostics ADEME classés F ou G, avec une
échelle continue jaune-orange-rouge ; une commune sans diagnostic dans le
sous-ensemble filtré apparaît en gris avec la valeur « Aucune donnée » dans la
légende. L’affichage est ajusté à la largeur du dashboard et la carte ne
récupère pas de fond de carte externe.

Le survol montre le nom et le code INSEE, le nombre de diagnostics F/G, le
nombre de diagnostics classables A–G et leur part F/G. Une sélection de
commune sur la carte met à jour les indicateurs détaillés sous la carte. Le
menu « Commune à consulter » permet aussi de sélectionner une commune ; le
bouton « Réinitialiser » efface la sélection et revient à la vue d’ensemble.
La carte, les détails, le graphique Top 15 et le tableau réutilisent tous le
même DataFrame filtré globalement par année et type de logement.

La part F/G est calculée comme `nombre_diagnostics_fg / nombre_diagnostics_exploitables × 100`.
Le dénominateur compte uniquement les classes énergétiques A à G. S’il est nul,
la part est indisponible. Une commune sans diagnostic correspondant aux filtres
conserve sa géométrie, mais ses indicateurs restent vides et son survol
l’indique explicitement.

Les contours proviennent de l’IGN — ADMIN EXPRESS COG CARTO, sous Licence
Ouverte Etalab 2.0 ; l’attribution affichée est « IGN — ADMIN EXPRESS COG
CARTO ». Les manifestes et la procédure de récupération figurent dans
`data/geo/communes_93_manifest.json` et ci-dessus.

## Analyses du dashboard

Toutes les analyses utilisent le même sous-ensemble filtré par année de DPE et
type de logement. Le KPI « communes couvertes » réutilise la validation et
l’harmonisation des codes de l’agrégation territoriale : seules les communes
avec un code du 93 valide sont comptées et `93059` est regroupé avec `93066`.
Le nombre affiché est un nombre de communes ayant des diagnostics dans le
sous-ensemble, sur un maximum de 39.

| Analyse | Question métier | Mesure et dénominateur |
|---|---|---|
| Répartition A–G | Quelles classes sont observées ? | Nombre de diagnostics par classe ; les lignes sans classe A–G n’entrent dans aucune barre. |
| Série mensuelle | Combien de diagnostics sont enregistrés chaque mois ? | Nombre de diagnostics ayant une date exploitable ; les mois incomplets sont signalés et les dates manquantes exclues. |
| Carte et Top 15 | Où se trouvent les diagnostics F/G, et quelles communes ont les volumes les plus élevés ? | Nombre de diagnostics F/G par commune. Le survol, le détail sélectionné et le tableau communal donnent aussi la part F/G parmi les diagnostics A–G classables. |
| Période de construction | Quelle part de diagnostics classables est F/G selon la période déclarée ? | Diagnostics F/G ÷ diagnostics avec classe A–G dans la période ; l’effectif classable est écrit sur chaque barre. |
| Énergie de chauffage | Quelle est la distribution des classes selon l’énergie principale ? | Part de chaque classe A–G dans les diagnostics A–G classables de la catégorie ; l’effectif de la catégorie est indiqué. |
| Type de logement | Quels types présentent le plus de diagnostics F/G et quelle part cela représente-t-il ? | Volume F/G et diagnostics F/G ÷ diagnostics classables A–G du type. |

La table des diagnostics individuels et le tableau exhaustif des communes sont
placés dans des sections repliables afin de garder les synthèses en premier.
Les résultats sur les caractéristiques décrivent des associations dans les
diagnostics ADEME. Ils ne démontrent pas de causalité et ne décrivent pas la
prévalence des passoires dans le parc immobilier. Aucun indicateur INSEE n’est
calculé.
La variable d’énergie de chauffage regroupe notamment plusieurs énergies ; la
catégorie « Électricité » ne permet pas de distinguer chauffage électrique
direct et pompe à chaleur.

Les comptes sont des diagnostics enregistrés, pas des logements uniques. La
carte et la part F/G ne mesurent donc pas la prévalence des passoires dans le
parc immobilier. Aucune donnée ni aucun indicateur INSEE n’est disponible dans
le dépôt et rien d’INSEE n’est représenté.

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
