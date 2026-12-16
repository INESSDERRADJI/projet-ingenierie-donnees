# Ingénierie des données de l’enseignement supérieur

Ce projet croise cinq sources pour décrire les établissements de
l’enseignement supérieur en 2022. Il réunit les formations et la
sélectivité Parcoursup, les diplômes délivrés, les données d’insertion
disponibles et les loyers d’annonce par commune. Les résultats sont
exportés en JSON et présentés sur une carte interactive.

## Licence et attribution des données

Le jeu de données dérivé est diffusé sous **Licence Ouverte Etalab 2.0**.
Le texte officiel en français est inclus dans [LICENSE-DATA](LICENSE-DATA).

| Source | Producteur ou diffuseur | Version utilisée | Licence |
|---|---|---|---|
| [Parcoursup — vœux et réponses des établissements](https://www.data.gouv.fr/datasets/parcoursup-2022-voeux-de-poursuite-detudes-et-de-reorientation-dans-lenseignement-superieur-et-reponses-des-etablissements-2) | Ministère chargé de l’Enseignement supérieur, SIES | Session 2022 | Licence Ouverte 2.0 |
| [InserSup — insertion professionnelle des diplômés](https://www.data.gouv.fr/datasets/insertion-professionnelle-des-diplomes-des-etablissements-denseignement-superieur-dispositif-insersup) | Ministère chargé de l’Enseignement supérieur, SIES | Promotion 2022 | Licence Ouverte 2.0 |
| [SISE — diplômes délivrés dans les établissements publics](https://www.data.gouv.fr/datasets/diplomes-delivres-dans-les-etablissements-publics-sous-tutelle-du-ministere-en-charge-de-lenseignement-superieur-et-de-la-recherche-1) | Ministère chargé de l’Enseignement supérieur, SIES | Année universitaire 2021–2022 | Licence Ouverte 2.0 |
| [Référentiel des principaux établissements d’enseignement supérieur](https://data.esr.gouv.fr/donnees-ouvertes/ods-fr-esr-principaux-etablissements-enseignement-superieur) | Ministère chargé de l’Enseignement supérieur | Extrait utilisé dans le référentiel nettoyé du projet | Licence Ouverte 2.0 |
| [Carte des loyers — loyers d’annonce par commune](https://www.data.gouv.fr/datasets/carte-des-loyers-indicateurs-de-loyers-dannonce-par-commune-en-2022) | Ministère chargé du Logement, DGALN/DHUP | Millésime 2022 | Licence Ouverte 2.0 |
| [Code officiel géographique](https://www.insee.fr/fr/information/6051727) | Insee | Communes au 1ᵉʳ janvier 2022, [fiche du millésime](https://www.insee.fr/fr/information/6051727) mise à jour le 17 mai 2022 | [Licence Ouverte](https://www.data.gouv.fr/datasets/code-officiel-geographique-1) |
| [Contours des communes administratives](https://www.data.gouv.fr/datasets/communes-administratives-au-1er-janvier-2022) | Sandre, d’après ADMIN EXPRESS COG 2022 de l’IGN | Communes au 1ᵉʳ janvier 2022 | Licence Ouverte 2.0 |

Le tableau identifie les millésimes ou extraits utilisés. Les dates de
dernière mise à jour des autres copies sources n’ont pas été établies.
Le JSON conserve la provenance des rapprochements et des agrégations.
Les fonds cartographiques externes conservent leurs propres conditions
d’utilisation et attributions.

Les données SISE et le référentiel ont été nettoyés manuellement.
Le pipeline démarre à partir des fichiers de `data/cleaned/`. Les jointures
et la validation lisent aussi `data/raw/fr-esr-parcoursup_2022.csv` pour
retrouver les identifiants Paysage par code de formation et UAI source.

## Arborescence

```text
.
├── data/
│   ├── raw/            # Données d’origine
│   ├── cleaned/        # Entrées du pipeline
│   ├── harmonized/     # Cinq CSV harmonisés
│   └── intermediate/  # Correspondances et tables préparées
├── src/
│   ├── exploration/
│   ├── nettoyage/
│   ├── harmonise.py
│   ├── preparation_jointures.py
│   ├── 01_ajustement.py
│   ├── 02_jointures_json.py
│   ├── 03_validation.py
│   └── 04_carte.py
├── output/             # Résultats finaux
├── documentation/
├── main.py
├── requirements.txt
└── LICENSE-DATA
```

## Rôle des scripts

| Script | Rôle |
|---|---|
| `main.py` | Lance les sept étapes dans l’ordre et s’arrête au premier échec. |
| `harmonise.py` | Harmonise les identifiants et les formats des cinq sources. |
| `exploration/verification_avant_jointures.py` | Vérifie les clés, la couverture, les disciplines et les années. |
| `preparation_jointures.py` | Prépare les loyers par commune et les correspondances UAI et disciplinaires. |
| `01_ajustement.py` | Prépare les tables par établissement, discipline et type de diplôme. |
| `02_jointures_json.py` | Joint les sources et génère le JSON, son schéma, le GeoJSON et le rapport. |
| `03_validation.py` | Valide le JSON et contrôle sa cohérence avec le GeoJSON. |
| `04_carte.py` | Génère la carte interactive à partir du GeoJSON. |
| `exploration/exploration_parcoursup.py` | Examine les quatre fichiers Parcoursup bruts. |
| `nettoyage/nettoyage_parcoursup.py` | Nettoie Parcoursup 2022–2025 et calcule la pression. |
| `nettoyage/nettoyage_insersup.py` | Nettoie les données InserSup. |
| `nettoyage/nettoyage_loyers.py` | Nettoie les loyers des appartements de 1 à 2 pièces et de 3 pièces ou plus. |

Les scripts de nettoyage et l’exploration Parcoursup peuvent être lancés
séparément.

## Installation et exécution

Depuis la racine du projet, avec Python installé :

```sh
python -m pip install -r requirements.txt
python main.py
```

## Résultats et carte

Les cinq CSV harmonisés sont écrits dans `data/harmonized/`.
Les correspondances, les loyers préparés et les tables d’ajustement
sont écrits dans `data/intermediate/`.

| Fichier dans `output/` | Contenu |
|---|---|
| `dataset_enseignement_superieur_2022.json` | Établissements et formations. |
| `schema_dataset.json` | Schéma du JSON final. |
| `etablissements_2022.geojson` | Points géolocalisés et fiches sans coordonnées dans le membre supplémentaire `sans_point`. |
| `hors_perimetre_parcoursup.csv` | Établissements exclus du périmètre effectif. Vide si Parcoursup seul est inclus. |
| `rapport_jointures.txt` | Bilan des jointures et de leur couverture. |
| `carte.html` | Carte interactive avec recherche et filtres. |

Ouvrir `output/carte.html` dans un navigateur. Une connexion Internet
est nécessaire pour charger les bibliothèques et les fonds cartographiques.
Le test facultatif `node tests/carte.cjs` exécute le JavaScript généré avec
un DOM et des objets Leaflet simulés, sans requête réseau.

La carte regroupe les formations directes et celles des composantes dans
un même sélecteur, par établissement d’origine. La vue de l’établissement
présente ses propres indicateurs. Lorsqu’une formation est sélectionnée,
la carte consulte sa fiche d’origine, y compris pour les loyers. Depuis
une composante, la rubrique repliable donne accès à la fiche de
l’institution. Les liens inverses sont construits en mémoire sans ajouter
de formation au JSON. La recherche de formation accepte aussi le code,
la commune du site et le nom de l’établissement d’origine.

## Limites

- Les données se rapportent à 2022. Les sources couvrent des cohortes
  et des périmètres différents.
- Les correspondances disciplinaires sont automatiques. Les blocs
  disciplinaires sans correspondance restent à `null` dans le JSON.
- InserSup fournit des effectifs et des informations de couverture par
  établissement. Les taux pondérés par établissement, discipline ou type de diplôme
  sont des indicateurs descriptifs, et non des taux officiels. Les
  salaires pondérés sont des moyennes de médianes. Le taux d’emploi et
  les médianes sont pondérés par les sortants. La part stable est pondérée
  par les salariés. Leur nombre se retrouve en arrondissant le produit
  du nombre de sortants par le taux d’emploi divisé par 100. Le script
  vérifie la compatibilité avec la précision du taux. Un poids nul ou une
  valeur absente exclut la ligne du calcul concerné.
- Le fichier SISE nettoyé contient 590 258 diplômes. L’écart avec le brut
  2021–2022 porte sur les HDR (1 504), PAREO et Dispositif rebond (540)
  et les CPGE (30). Les effectifs affichés couvrent le périmètre nettoyé.
- Pour chaque taux à 12 mois, le salaire et le nombre de diplômes SISE,
  la carte privilégie la discipline. À défaut, elle affiche la valeur de
  l’établissement avec la mention « Établissement entier ». Cette valeur
  ne décrit pas la formation. Si les deux niveaux sont absents, la carte
  consulte l’institution identifiée par `etablissement_id_paysage` lorsque
  celui-ci correspond à un UAI distinct et unique du référentiel. Elle
  précise son nom ou indique « Non disponible » en l’absence de valeur.
  Ce lien concerne la formation et ne prouve pas une tutelle juridique.
  Les UAI restent séparés. Les valeurs de contexte ne doivent pas être
  additionnées sur les formations.
- Sans code géographique, le bloc `loyers_commune_declaree` fournit un
  contexte séparé si toutes les formations déclarent le même couple
  commune et département, déjà vérifié pour un autre UAI dans la table
  COG, avec un code unique dans les loyers du département. Le point GPS
  de cet établissement reste non confirmé pour cette commune.
- L’estimation pour un studio correspond au loyer d’annonce communal
  au m² des logements de 1 à 2 pièces, multiplié par 30. Le ratio
  loyer/salaire utilise uniquement le salaire disciplinaire.
