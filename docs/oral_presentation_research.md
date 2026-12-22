# DPE Insight — dossier de recherche pour la présentation orale

**État vérifié le 7 décembre 2026.** Ce document décrit le code, la documentation, l’historique Git et les fichiers de données locaux observés à cette date. Les résultats chiffrés proviennent du snapshot ADEME local relevé pendant l’audit ; ils peuvent changer après une nouvelle extraction. Les mentions **Vérifié**, **Non documenté**, **Incertain** et **Non implémenté** distinguent les faits des limites de preuve.

## 1. Contexte et objectifs

Le projet DPE Insight s’inscrit dans le projet universitaire Projet 1 / UE01, sujet A.4 « rénovation énergétique des logements ». Il vise à mettre à disposition du service habitat du conseil départemental de la Seine-Saint-Denis une exploration des diagnostics de performance énergétique enregistrés dans le département : leur volume, leur répartition géographique et les caractéristiques présentes dans les DPE associés aux classes F et G.

La question de travail peut se résumer ainsi : **combien de diagnostics F/G sont enregistrés, où se trouvent-ils et quelles caractéristiques de logement leur sont associées ?** Le dashboard est un outil descriptif d’exploration et de ciblage de questions, pas un recensement du parc immobilier ni une mesure de prévalence des passoires.

**Public cible :** le service habitat du conseil départemental, en particulier des décideurs qui ont besoin d’une lecture territoriale simple pour alimenter la réflexion sur les aides à la rénovation. L’interface expose les volumes et dénominateurs pour aider à distinguer un grand nombre de diagnostics d’une part élevée. Elle ne contient pas les données INSEE de parc qui permettraient de calculer une couverture ou un taux par logement.

## 2. Équipe et contributions établies

Les contributions ci-dessous sont établies à partir des auteurs de commits et de PR visibles, non à partir d’une répartition de tâches supposée. Les identifiants Git peuvent être des noms de compte plutôt que des noms civils. Une ligne de commit ne permet pas de déduire à elle seule le partage réel du travail.

| Auteur tel qu’indiqué dans les traces | Contributions visibles | Preuves principales |
|---|---|---|
| Yahia Thierno Maiga (des commits plus anciens utilisent aussi `Yahia` ou le compte GitHub `yahiathiernom-star`) | Téléchargement ADEME, correctif de rapprochement communal INSEE, fondations du dashboard et développements KPI, communes, carte, caractéristiques, documentation de lancement et vue écran unique. | Commits `2b93f53`, `977fd6a`, puis `703b478` à `faec629`; PR #4, #9 et #11 selon l’historique disponible. |
| Ton Talmat / compte `linatalmat` | Squelette initial du projet et préparation des scripts d’intégration INSEE. | Commits initiaux et commits `da2d570`, `bf2ad46`, `ee9bb1c`, `0429b60`; PR #1 et #8. Les traces relient ces identités par l’adresse de commit, mais ne documentent pas l’organisation de l’équipe. |
| Melyssa Bertille (`melssbl92`) | Nettoyage des DPE et documentation de l’audit des anomalies. | Commits `fcdbe6b` et `7d2da38`, PR #6. |
| `siham2006-HUB` | Analyses descriptives, tests d’hypothèses et documentation des résultats exploratoires. | Commits `cc2c889`, `b8713cf`, `52fe277`, PR #7. |

**Limite d’attribution :** les commits identifient les personnes qui ont enregistré des changements, mais les documents ne donnent pas une matrice complète de responsabilités, de relectures ou de travail oral. Il faut demander à l’équipe de confirmer la répartition des tâches avant de l’annoncer comme attribution exhaustive.

## 3. Sources de données

### ADEME — diagnostics de performance énergétique

| Élément | Information constatée |
|---|---|
| Organisme et jeu | ADEME, jeu des DPE de logements existants, service Data Fair `dpe03existant` (le README donne aussi l’URL de la page dataset). |
| Endpoint de collecte | `https://data.ademe.fr/data-fair/api/v1/datasets/dpe03existant/lines` — `src/download.py`. |
| Extraction locale auditée | Manifeste `data/raw/dpe_93_manifest.json` : récupérée le **16 novembre 2026 à 22:14:50 UTC**, snapshot complet déclaré, **419 164 lignes**, filtre département 93. |
| Période des diagnostics | Du **1er juillet 2021 au 11 novembre 2026** selon le rapport de nettoyage et le champ date ; il s’agit de la période couverte par les diagnostics, pas de la date de collecte. |
| Colonnes retenues à la collecte | Identifiant DPE, date d’établissement, étiquettes énergie et GES, consommation et émissions par m², surface, année/période de construction, type de bâtiment, énergie principale de chauffage, codes département/commune et nom de commune. La liste est déclarée dans `src/download.py`. |
| Couverture | Enregistrements filtrés sur le département 93, et non échantillon de logements tiré pour représenter le parc. |
| Licence | **Non documentée dans les fichiers de collecte audités.** Ne pas annoncer une licence précise sans vérifier les conditions ADEME actuellement applicables au jeu. |
| Rôle | Source des lignes DPE, des caractéristiques, des dates et des communes utilisées par les indicateurs du dashboard. |

Le fichier brut et le fichier nettoyé sont présents localement mais exclus du suivi Git (les emplacements versionnés ne contiennent que `.gitkeep`). Le manifeste brut indique le SHA-256 `89c34b7f4f00b8c91d42c54a5c325eb0374aa77c0049bdd7dab54908bbf1bbb2`. Pour reproduire exactement les chiffres, conserver cet extract et son manifeste ; un téléchargement ultérieur peut produire d’autres résultats.

### IGN — contours des communes

| Élément | Information constatée |
|---|---|
| Organisme / produit | IGN, ADMIN EXPRESS COG CARTO. |
| Source | WFS Géoplateforme `https://data.geopf.fr/wfs/ows`, couche `ADMINEXPRESS-COG-CARTO.LATEST:commune`. |
| Fichier local | `data/geo/communes_93.geojson`, 39 géométries `MultiPolygon`, codes et noms dans les propriétés. |
| Collecte | 4 décembre 2026, édition COG 2026, filtre département 93, CRS:84. Le manifeste se trouve dans `data/geo/communes_93_manifest.json`. |
| Clé et licence | `code_insee`, jointure exacte par code INSEE en chaîne ; Licence Ouverte / Open License Etalab 2.0. Attribution prévue : « IGN — ADMIN EXPRESS COG CARTO ». |
| Rôle | Contours communaux pour la choroplèthe, sans fond de carte externe. |

Le GeoJSON et son manifeste sont suivis par Git afin que la jointure soit reproductible sans requête réseau. L’empreinte déclarée dans le manifeste est `b56fb2cb4206fe2f8359a240bc4a17fbec7d4fe3b5cd06d6a4bef6547deed535`.

### INSEE — intégration préparée, données absentes

Des scripts de téléchargement/nettoyage/calcul existent (`src/download_insee.py`, `src/cleaning_insee.py`, `src/indicators_insee.py`, `src/join_insee_ademe.py`). Les sources mentionnées sont l’API MELodi pour le recensement du logement (`DS_RP_LOGEMENT_PRINC`) et l’API `geo.api.gouv.fr` pour les communes. La documentation de scripts indique une année statistique 2023 et un millésime géographique 2026. **Aucun fichier INSEE source ou indicateur n’est présent dans `data/` et le dashboard ne charge pas ces modules.** Il n’y a donc aucune mesure INSEE à présenter. La licence n’est pas consignée dans les fichiers du projet. Les traces de PR rapportent un problème TLS lors de l’obtention des données ; les scripts ne prouvent pas qu’une intégration complète est disponible.

## 4. Préparation et traitement des données

Le pipeline réellement implémenté est le suivant :

1. **Acquisition ADEME** — `src/download.py` interroge Data Fair en pages, demande les champs retenus, filtre le département 93, vérifie le périmètre et le compte attendu, puis écrit un CSV gzip et un manifeste (date, nombre de lignes, empreinte). Un chemin de repli par `curl` est prévu pour les échecs de certificats TLS.
2. **Contrôles et nettoyage** — `src/cleaning.py` charge l’extract, contrôle le périmètre 93, les identifiants `numero_dpe` et les étiquettes. Il convertit les dates, valeurs numériques et catégories. Le rapport indique 419 164 lignes brutes et nettoyées : aucune ligne n’a été supprimée lors du nettoyage audité.
3. **Communes** — le nom canonique est déterminé par code à partir du nom le plus fréquent. Les transformations conservent les codes INSEE comme chaînes ; les indicateurs territoriaux valident le format `93` + trois chiffres. Le mapping du code historique de Pierrefitte `93059` vers Saint-Denis `93066` est documenté dans `src/join_insee_ademe.py` et réutilisé par `app/metrics.py` / `app/geography.py`.
4. **Variables dérivées et qualité** — `add_analysis_columns` dans `src/cleaning.py` crée le marqueur F/G (`passoire`), le mois, l’année de diagnostic, l’indicateur de période avant 1975 et la catégorie d’énergie de chauffage. Des indicateurs de qualité signalent les valeurs atypiques, incohérences et mois incomplets. Les valeurs aberrantes sont signalées ; elles ne conduisent pas à retirer des lignes du CSV nettoyé audité.
5. **Rapport et fichier produit** — sortie nettoyée attendue : `data/processed/dpe_93_clean.csv.gz`; bilan qualité : `data/processed/dpe_93_clean_report.json`. Colonnes métier clés pour l’application : `numero_dpe`, `date_etablissement_dpe`, `annee_dpe`, `etiquette_dpe`, `code_insee_ban`, `commune`, `type_batiment`, `periode_construction`, `energie_chauffage`, `passoire`, `flag_mois_incomplet`.
6. **Chargement dashboard** — `app/data.py` lit uniquement les colonnes d’affichage nécessaires (`usecols`), garde les identifiants comme chaînes, convertit les dates et fournit le filtre commun `filter_dashboard_data`. Les données sont mises en cache par `st.cache_data` dans `app/dashboard.py`.
7. **Agrégation et jointure géographique** — `commune_indicators` dans `app/metrics.py` agrège les classes exploitables A–G par code, compte F/G parmi celles-ci, calcule la part et harmonise `93059` → `93066`. `join_commune_indicators_to_geojson` dans `app/geography.py` réalise ensuite une jointure exacte ; elle ne rapproche pas les noms approximativement.

Le contrôle documenté rapporte 40 codes ADEME bruts, réduits à 39 codes harmonisés, 39 codes/géométries IGN, 39 associations exactes, zéro code ADEME sans géométrie et zéro géométrie sans indicateur. Les 5 505 lignes portant l’ancien code sont regroupées sous `93066` ; la documentation de décisions indique 413 diagnostics F/G parmi celles-ci.

### Manquants, doublons et réserves de qualité

Le rapport qualité local relève notamment : année de construction manquante pour 158 604 lignes, surface manquante pour 10 266, et cinq valeurs manquantes pour chacun des champs consommation et émissions. Il signale 10 891 incohérences d’année/période de construction, 56 valeurs de consommation signalées comme aberrantes, 92 surfaces signalées comme aberrantes, 1 185 diagnostics dans le dernier mois incomplet et 27 variantes de nom de commune. Ces indicateurs sont des drapeaux de contrôle, pas nécessairement des exclusions analytiques.

`docs/anomalies.md` indique qu’aucun doublon de `numero_dpe` ni aucune ligne exactement dupliquée n’a été identifié. Il n’existe pas d’identifiant universel du logement permettant d’identifier plusieurs DPE du même bien : l’absence de doublons de numéro ne prouve donc pas l’unicité des logements. Les diagnostics de type `immeuble` peuvent concerner un immeuble entier.

## 5. Architecture technique

| Composant | Rôle oralement explicable | Fichier principal |
|---|---|---|
| Interface | Point d’entrée Streamlit, filtre global, onglets, sections et interactions. | `app/dashboard.py` |
| Lecture et filtres | Charge le CSV nettoyé avec les colonnes utiles et filtre année/type. | `app/data.py` |
| Métriques | KPI, classes A–G, mois, agrégats communaux et caractéristiques. | `app/metrics.py` |
| Cartographie | Contrôle/jointure exacte des indicateurs et géométries. | `app/geography.py` |
| Carte | Construit la carte interactive Plotly et interprète la sélection. | `app/map_visualization.py` |
| Graphiques de caractéristiques | Construit les graphes de période, chauffage et type. | `app/visualizations.py` |
| Ingestion/nettoyage | Téléchargement ADEME et préparation du fichier exploitable. | `src/download.py`, `src/cleaning.py` |
| Analyses exploratoires | Fonctions historiques d’analyse, tableaux statistiques et tests d’association. | `src/indicators.py`, `docs/analysis.md` |
| Tests | Tests de chargement, filtres, KPI, agrégations, carte, jointure et figures. | `tests/` |

Technologies déclarées dans `requirements.txt` : Python, Streamlit, pandas, Plotly et bibliothèques d’analyse/visualisation dont NumPy, SciPy, Matplotlib et Seaborn ; les versions sont épinglées. L’entrée est `app/dashboard.py`. Commande depuis la racine, environnement installé et fichier nettoyé présent :

```bash
python3 -m streamlit run app/dashboard.py
```

## 6. Définitions exactes des indicateurs du dashboard

Les filtres globaux année et type de bâtiment produisent un seul DataFrame filtré, réutilisé par les onglets et la carte. Les sélections « toutes les valeurs » sont le comportement par défaut. Les codes INSEE restent textuels. Les valeurs manquantes sont affichées/prises en compte selon la fonction et ne sont pas transformées en observations inventées.

| Élément visible | Calcul et dénominateur exacts | Filtres / colonnes / code |
|---|---|---|
| Diagnostics analysés | Nombre de lignes après filtres, `len(data)`. | Année + type ; `app/metrics.py:overview_metrics`. Une ligne représente un diagnostic. |
| Diagnostics F/G | Nombre de lignes dont `etiquette_dpe` vaut F ou G parmi les classes valides A–G. | Même filtres ; `PASSOIRE_LABELS` et `LABELS` de `src/cleaning.py`, `overview_metrics`. |
| Part F/G | `nombre F/G ÷ nombre de diagnostics avec étiquette A–G × 100`; indisponible si le dénominateur est nul. | Même filtres ; `overview_metrics`. Ce n’est pas la part du parc immobilier. |
| Communes couvertes | Nombre de codes de commune valides du 93 ayant des lignes dans le filtre, après 93059→93066. Ce KPI compte les communes présentes, sur 39, pas les diagnostics. | `commune_indicators` puis `overview_metrics`. |
| Classes A–G | Nombre de diagnostics par lettre, catégories toujours présentées dans l’ordre A à G ; classe absente = zéro. Les valeurs non classées n’entrent pas dans les barres. | `energy_class_counts`, `app/metrics.py`. |
| Série mensuelle | Nombre de lignes datées par mois d’établissement ; les dates manquantes sont exclues. Les mois marqués incomplets sont signalés ; fallback : le mois le plus récent est incomplet si le drapeau n’existe pas. | Filtres ; `monthly_diagnostic_counts`, `app/metrics.py`, puis `_render_temporal_analysis`. Cela compte des DPE enregistrés, pas une évolution du parc. |
| Carte et Top 15 | Nombre de diagnostics F/G par code communal exact. Le survol/détail fournit aussi le compte A–G et `F/G ÷ A–G × 100`. | Filtres ; `commune_indicators`, `geography.py`, `map_visualization.py`. La carte sert à localiser, le classement à comparer les rangs. |
| Période de construction | F/G et part F/G par période ; dénominateur = diagnostics de la période avec étiquette A–G. Le nombre classable est visible. | `construction_period_indicators`, `grouped_fg_indicators`, `app/visualizations.py`. « Non renseigné » est une catégorie si présente. |
| Énergie principale de chauffage | Distribution des classes A–G en pourcentage au sein de chaque catégorie d’énergie ; chaque barre totalise 100 % des diagnostics classables de cette énergie. L’effectif est indiqué. | `heating_energy_label_distribution`. La catégorie électrique agrège des situations différentes. |
| Type de logement | Volume F/G, diagnostics totaux, effectif classable A–G et part F/G par type. | `housing_type_indicators` et `grouped_fg_indicators`; catégories ADEME dont maison, appartement, immeuble et non renseigné. |

Le module historique `src/indicators.py` a des définitions différentes de certaines analyses : sa fonction `logements()` ne conserve que maisons et appartements ; elle exclut donc les 10 241 DPE d’immeuble présents dans le snapshot courant. `indicators_by_month()` et `energy_classes_by_month()` écartent le dernier mois incomplet via `mois_complets()`. Le dashboard actuel, lui, conserve le mois incomplet et le signale, et les fonctions de caractéristiques incluent tous les types sous le filtre sélectionné. Ne pas mélanger les tableaux issus de ces deux méthodes.

## 7. Résultats analytiques vérifiés sur le snapshot local

Les chiffres ci-dessous ont été recalculés à partir du fichier nettoyé local et selon les définitions du dashboard, toutes années et tous types. Ils sont descriptifs des **419 164 diagnostics** du snapshot extrait le 16 novembre 2026, pas du parc résidentiel. Les comptes sont des dossiers DPE et pas des logements uniques.

### Vue d’ensemble et classes

- Total : **419 164 diagnostics**.
- Classes F ou G : **39 336 diagnostics** (24 169 F et 15 167 G).
- Part F/G parmi les diagnostics classables A–G : **9,38 %**.
- Communes couvertes après harmonisation : **39 sur 39**.
- Distribution des classes : A **1 116** ; B **16 967** ; C **166 137** ; D **123 874** ; E **71 734** ; F **24 169** ; G **15 167**.

### Volumes et parts par commune

Les communes au plus grand volume de diagnostics F/G ne sont pas toujours celles ayant la plus grande part F/G. Exemples calculés sur l’ensemble des DPE filtrés :

| Commune (INSEE) | Diagnostics classables A–G | F/G | Part F/G parmi A–G |
|---|---:|---:|---:|
| Montreuil (93048) | 35 797 | 3 944 | 11,02 % |
| Aubervilliers (93001) | 23 659 | 2 791 | 11,80 % |
| Saint-Denis (93066, incluant l’ancien 93059) | 40 892 | 2 434 | 5,95 % |
| Pantin (93055) | 30 486 | 2 261 | 7,42 % |
| Saint-Ouen-sur-Seine (93070) | 11 678 | 1 909 | 16,35 % |

Par part F/G parmi A–G (avec effectifs, utile pour éviter de comparer des pourcentages sans dénominateur) : Le Raincy **832/3 997 = 20,82 %** ; Dugny **608/2 976 = 20,43 %** ; Drancy **1 799/9 539 = 18,86 %** ; Les Pavillons-sous-Bois **980/5 198 = 18,85 %** ; Villemomble **1 448/8 525 = 16,99 %**. Les deux classements répondent à des questions distinctes : volume de diagnostics F/G et part dans les diagnostics classables enregistrés.

### Période de construction

| Période | F/G / diagnostics A–G | Part |
|---|---:|---:|
| Avant 1948 | 21 724 / 69 356 | 31,32 % |
| 1948–1974 | 15 692 / 176 172 | 8,91 % |
| 1975–1977 | 773 / 20 861 | 3,71 % |
| 1978–1982 | 618 / 20 517 | 3,01 % |
| 1983–1988 | 164 / 17 203 | 0,95 % |
| 1989–2000 | 177 / 32 748 | 0,54 % |
| 2001–2005 | 135 / 10 135 | 1,33 % |
| 2006–2012 | 35 / 25 170 | 0,14 % |
| 2013–2021 | 15 / 35 593 | 0,04 % |
| Après 2021 | 3 / 11 409 | 0,03 % |

La part observée est la plus élevée pour la période avant 1948. Cela décrit les DPE classables par période ; cela ne démontre ni causalité ni le risque relatif des logements du département. Une grande proportion d’années de construction est manquante et les dates/périodes ont des incohérences signalées.

### Énergie de chauffage

Quelques catégories, avec F/G et dénominateur A–G : fioul **3 579/4 915 = 72,82 %** ; bois **153/933 = 16,40 %** ; électricité **13 828/103 026 = 13,42 %** ; gaz naturel **19 790/192 622 = 10,27 %** ; réseau de chaleur **1 927/116 659 = 1,65 %** ; GPL/propane **46/985 = 4,67 %**. Les catégories très petites ne permettent pas une lecture robuste : « autre » compte 13 diagnostics (13 F/G) et « non renseigné » 11 (0 F/G). Ces comparaisons sont associatives ; les variables ne contrôlent pas l’âge, la taille, le type ou d’autres facteurs. « Électricité » ne sépare pas chauffage direct et pompe à chaleur.

### Type de bâtiment

| Type ADEME | Diagnostics classables A–G | F/G | Part |
|---|---:|---:|---:|
| Appartement | 372 745 | 27 390 | 7,35 % |
| Maison | 36 178 | 10 825 | 29,92 % |
| Immeuble (DPE potentiellement à l’échelle de l’immeuble) | 10 241 | 1 121 | 10,95 % |

Les appartements forment le plus grand volume absolu de DPE F/G parmi ces catégories, tandis que les DPE de maisons ont une part F/G plus élevée dans cet extract. La catégorie « immeuble » ne doit pas être interprétée comme le nombre de logements concernés.

### Temps

La série mensuelle du dashboard compte les diagnostics établis et conserve les mois incomplets en les signalant. Le snapshot couvre 65 mois, avec un dernier mois, novembre 2026, arrêté au 11 novembre : **1 185 diagnostics**, marqué incomplet. Les débuts de série sont aussi partiels : juillet 2021 compte 868 diagnostics et août 763 ; le code ne les marque pas explicitement comme mois incomplets. Un volume mensuel ne mesure pas l’évolution du stock de logements. L’effet des dates de réforme et des évolutions de méthode est une piste d’analyse, pas une causalité démontrée ici.

**Écart avec les anciens chiffres de `docs/analysis.md` :** cette analyse antérieure excluait le type `immeuble` et utilisait les fonctions historiques `logements()`. Elle rapporte 408 923 DPE et 38 215 F/G (9,35 %), ainsi que des rangs communaux légèrement différents. Ces résultats ne sont pas ceux du dashboard actuel qui inclut tous les types. Pour l’oral, utiliser un seul périmètre annoncé et ses dénominateurs ; les résultats présentés dans ce dossier suivent le dashboard actuel.

## 8. Interface et parcours utilisateur

L’application s’ouvre sur le titre **« DPE 93 · Seine-Saint-Denis »**, une question d’orientation sur les diagnostics F/G et la période effective des dates. La barre latérale contient les filtres globaux d’année et de type, la sélection d’une commune et un bouton de réinitialisation. La sélection de carte est synchronisée avec le contrôle de commune ; les détails s’affichent dans la barre latérale.

Les quatre onglets sont :

1. **Vue d’ensemble** : deux blocs KPI (diagnostics totaux et communes couvertes ; F/G et part des classes A–G), miniature A–G, carte choroplèthe des 39 communes, Top 15 des volumes F/G. La carte colore par nombre de diagnostics F/G. Au survol : nom/code, volume F/G, effectif classable et part. Une commune sans diagnostic sous les filtres garde sa géométrie et apparaît sans indicateur, plutôt que de recevoir une valeur inventée.
2. **Évolution mensuelle** : courbe du volume daté, mois incomplets signalés visuellement et par avertissement ; dates manquantes exclues et comptées dans une note.
3. **Caractéristiques** : sous-onglets Construction, Énergie de chauffage et Type de logement. Les titres/captions précisent les dénominateurs et l’absence d’interprétation causale.
4. **Données détaillées** : tableau communal exhaustif et expander de lignes DPE individuelles après filtres.

Le layout CSS vise une vue d’ensemble sans défilement sur grands écrans (largeur ≥1200 px, hauteur ≥760 px) ; sur écran plus petit, le contenu défile pour éviter le rognage. Les autres onglets restent naturellement plus longs. L’audit décrit la structure à partir du code et du README ; aucune capture d’écran nouvelle n’a été prise dans cet audit.

## 9. Limites réelles et interprétation

- **Un DPE n’est pas un logement unique.** Un même bien peut être diagnostiqué plusieurs fois ; l’identifiant DPE est unique mais l’identifiant du logement n’est pas disponible. Certains DPE « immeuble » couvrent potentiellement un bâtiment, pas chaque logement.
- **Échantillon ADEME non exhaustif/représentatif.** La couverture dépend de la production et de la transmission des diagnostics, notamment de situations de vente ou de location. Les volumes et la part F/G du dashboard ne donnent pas la prévalence du parc.
- **Codes de classe absents/inexploitables.** Le dénominateur des parts est explicitement A–G. Les lignes sans classe ne sont pas dans ce dénominateur.
- **Données de caractéristiques incomplètes.** Année de construction manquante pour 158 604 lignes ; les incohérences année/période sont signalées. Les comparaisons par période reflètent aussi les manquants et la qualité de saisie.
- **Chauffage agrégé.** L’électricité réunit chauffage direct et pompes à chaleur ; aucune conclusion sur une technologie particulière n’est permise. Les catégories de faible effectif sont fragiles.
- **Temps et changements réglementaires.** Novembre 2026 est incomplet ; les premiers mois de 2021 paraissent partiels sans drapeau explicite. Les modalités de DPE ont évolué (notamment changements réglementaires signalés dans `docs/anomalies.md`), ce qui peut influer sur les comparaisons temporelles.
- **Pas d’indicateur INSEE intégré.** Pas de dénominateur de logements par commune, type ou période ; impossible d’estimer une prévalence dans le parc ou de comparer à la structure du parc.
- **Carte = volume.** La teinte dépend du volume F/G, qui peut varier avec le volume global de diagnostics. Le survol donne aussi la part F/G parmi les diagnostics classables, à interpréter avec le dénominateur.
- **Licence ADEME non consignée.** Vérifier les conditions de réutilisation avant diffusion externe des extractions. La licence IGN, elle, est documentée.

## 10. Conformité aux exigences

### Codes TB-01 à TB-08 et ET-02 à ET-05

**Non vérifiable à partir des éléments du dépôt.** La recherche dans le dépôt, les documents de spécification disponibles et les PR ne retrouve pas la définition textuelle ni le rattachement de ces identifiants. Il serait trompeur d’attribuer un statut métier à des codes sans leur libellé. Avant la présentation de conformité, récupérer le cahier des charges original qui définit TB-01…TB-08 et ET-02…ET-05, puis refaire le rapprochement. Le tableau ci-dessous rend cette absence explicite.

| Exigence | Statut | Preuve / raison |
|---|---|---|
| TB-01 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| TB-02 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| TB-03 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| TB-04 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| TB-05 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| TB-06 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| TB-07 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| TB-08 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| ET-02 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| ET-03 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| ET-04 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |
| ET-05 | Non vérifiable | Libellé de l’exigence introuvable dans les sources examinées. |

### Vérification des questions fonctionnelles retrouvées dans le projet

Les documents de projet formulent cinq questions métier, plutôt que d’utiliser les codes TB/ET ci-dessus. Tableau fondé sur les fonctionnalités actuelles :

| Question documentée | État observé | Éléments probants |
|---|---|---|
| Q1 — Où sont les diagnostics F/G ? | **Réalisé** | Agrégation communale, carte IGN, survol/sélection, Top 15 ; jointure exacte 39/39. |
| Q2 — Quels types sont concernés ? | **Réalisé** | Sous-onglet type : volumes et parts F/G; inclut la catégorie immeuble. |
| Q3 — Quelle relation avec la période de construction ? | **Réalisé** | Part F/G parmi A–G et effectifs par période. |
| Q4 — Quelle relation avec l’énergie de chauffage ? | **Partiellement réalisé** | Répartition A–G par énergie et effectifs ; pas de distinction chauffage électrique direct/pompe à chaleur. |
| Q5 — Comment évoluent le nombre et la répartition des classes ? | **Partiellement réalisé** | Le volume mensuel est dans le dashboard ; la répartition mensuelle A–G/F-G n’y est pas. `src/indicators.py` contient une fonction historique `energy_classes_by_month`, mais celle-ci n’est pas branchée à l’interface et utilise son propre périmètre maisons/appartements/mois complets. |

## 11. État du projet, Git et pistes suivantes

Au contrôle du 7 décembre 2026, branche courante `feature/dpe-insight-dashboard`, dernier commit `faec629 feat: add single-screen dashboard overview`. La branche locale est synchronisée avec `origin/feature/dpe-insight-dashboard` ; le working tree était propre avant création de ce rapport. L’historique montre que le commit courant a été intégré dans `origin/main` via PR #11, fusionnée le 7 décembre. La branche `origin/develop` ne contient pas ce commit au contrôle ; aucune conclusion n’est tirée sur une intention de livraison.

Jalons visibles : initialisation (10 novembre), acquisition ADEME (16 novembre), nettoyage/anomalies (19 novembre), analyses exploratoires et hypothèses (26 novembre), préparation INSEE (fin novembre/début décembre), puis fondations du dashboard, métriques, analyse communale, contours IGN, jointure, carte, caractéristiques et vue une page (3–7 décembre). Les commits d’application récents et le README sont ceux indiqués dans la section équipe.

**État technique :** dashboard fonctionnel d’après code, README et historiques de validation. Le README donne la commande exacte et les étapes de préparation. La suite actuelle contient six fichiers de tests : chargement/filtres, métriques, visualisations caractéristiques, géographie, snapshot GeoJSON et carte. Les notes de validation antérieures du travail dashboard rapportent 38 tests réussis, compilation, `git diff --check`, démarrage Streamlit et AppTest avec 7 graphiques et scénarios de filtres. **Ces commandes n’ont pas été relancées pour ce dossier de recherche** ; ce chiffre est un historique de validation, pas une exécution effectuée aujourd’hui.

Pistes explicitement appuyées par les lacunes constatées : obtenir et valider les fichiers INSEE avant toute comparaison au parc ; expliciter les mois de début partiels et documenter les ruptures de méthode pour l’analyse temporelle ; conserver les effectifs auprès des parts ; documenter la licence ADEME ; faire confirmer les identifiants TB/ET et la répartition d’équipe. Toute nouvelle source ou tout nouvel indicateur doit être validé avant intégration.

## 12. Structure orale suggérée

1. **Besoin du service habitat** — comprendre où les DPE F/G sont enregistrés pour nourrir le ciblage territorial, avec la prudence sur le périmètre observé.
2. **Question et objectif** — combien, où, quelles caractéristiques ; rappeler que l’unité est le diagnostic.
3. **Données** — ADEME, couverture 2021–2026 et extraction du 16/11/2026 ; IGN pour les 39 communes ; INSEE préparé mais absent.
4. **Méthode** — collecte, nettoyage sans suppression de lignes dans le snapshot, contrôles qualité, harmonisation 93059→93066, agrégations et jointure exacte.
5. **Architecture et démonstration** — filtres globaux, vue d’ensemble, survol/sélection carte, évolution mensuelle, trois analyses de caractéristiques, tables détaillées.
6. **Résultats clés** — 419 164 diagnostics, 39 336 F/G, 9,38 % des diagnostics A–G ; montrer séparément communes à volume élevé et communes à part élevée ; période ancienne et chauffage fioul en résultats descriptifs avec leurs effectifs.
7. **Limites** — DPE ≠ logement unique, extract ADEME ≠ recensement, manquants, petites catégories, électricité agrégée, absence de dénominateurs INSEE.
8. **Suite et conformité** — intégrer INSEE seulement après disponibilité/validation, affiner les précautions temporelles, obtenir la définition officielle TB/ET et confirmer les contributions de chaque membre.

### Phrase de synthèse possible

« DPE Insight transforme les diagnostics ADEME de Seine-Saint-Denis en une exploration filtrable par année et type : on voit leur volume, leur localisation dans les 39 communes et les caractéristiques déclarées associées aux classes F/G. Les résultats décrivent les diagnostics enregistrés, pas l’ensemble des logements ; ils servent à orienter des questions et à préparer un ciblage, pas à estimer seuls la prévalence des passoires. »

## 13. Références de vérification

- Spécification de périmètre et lecture : `README.md`, `docs/questions.md`.
- Anomalies : `docs/anomalies.md`.
- Résultats exploratoires historiques : `docs/analysis.md` (périmètre maisons/appartements, distinct du dashboard actuel).
- Décisions méthodologiques : `docs/decisions.md`.
- Pipeline ADEME : `src/download.py`, `src/cleaning.py`.
- Pipeline INSEE préparatoire : `src/download_insee.py`, `src/cleaning_insee.py`, `src/indicators_insee.py`, `src/join_insee_ademe.py`.
- Chargement, calculs et interface : `app/data.py`, `app/metrics.py`, `app/dashboard.py`.
- Carte et jointure : `app/geography.py`, `app/map_visualization.py`, `data/geo/communes_93_manifest.json`, `docs/territorial_analysis.md`.
- Graphiques : `app/visualizations.py`.
- Données et extraction : `data/raw/dpe_93_manifest.json`, `data/processed/dpe_93_clean_report.json` (fichiers locaux ignorés par Git).
- Dépendances et lancement : `requirements.txt`, `README.md`.
- Validation automatique : `tests/`.
- Historique : `git log --all`, branche `feature/dpe-insight-dashboard`, PR #1, #4, #6–#11 dans le dépôt GitHub.
