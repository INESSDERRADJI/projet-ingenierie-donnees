"""
03_validation.py
================
ETAPE 3 : verifier le dataset final.

  1. Validation du JSON avec son schema (JSON Schema, brouillon 2020-12)
  2. Controles de coherence entre les niveaux (etablissement / formations)
  3. Coherence du GeoJSON avec le JSON
  4. Resume de couverture (utile pour la discussion critique du rapport)

Necessite : pip install jsonschema
Code de sortie 0 si tout est OK, 1 sinon.
"""

import json
import sys
from collections import Counter
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit("Module manquant : pip install jsonschema")

dossier = Path(__file__).resolve().parent


def charger(nom):
    with open(dossier / nom, encoding="utf-8") as f:
        return json.load(f)


dataset = charger("dataset_enseignement_superieur_2022.json")
schema = charger("schema_dataset.json")
geojson = charger("etablissements_2022.geojson")
etabs = dataset["etablissements"]
erreurs = []

# ---------------------------------------------------------------------------
print("1. VALIDATION PAR LE SCHEMA")
Draft202012Validator.check_schema(schema)
validateur = Draft202012Validator(schema)
problemes = sorted(validateur.iter_errors(dataset), key=lambda e: list(e.path))
if problemes:
    for e in problemes[:15]:
        chemin = "/".join(str(p) for p in e.path)
        erreurs.append(f"schema : {chemin} -> {e.message[:150]}")
    print(f"  {len(problemes)} erreur(s) de schema (15 premieres listees plus bas)")
else:
    print(f"  OK : {len(etabs)} etablissements conformes au schema")

# ---------------------------------------------------------------------------
print("\n2. COHERENCE ENTRE LES NIVEAUX")
uai = [e["uai"] for e in etabs]
if len(uai) != len(set(uai)):
    erreurs.append("UAI en double dans le dataset")
else:
    print(f"  OK : {len(uai)} UAI uniques")

codes_formations = [f["code_formation"] for e in etabs for f in e["formations"]]
if len(codes_formations) != len(set(codes_formations)):
    erreurs.append("code_formation present dans plusieurs etablissements")
else:
    print(f"  OK : {len(codes_formations)} formations, codes uniques")

incoherents = 0
for e in etabs:
    s, formations = e["selectivite"], e["formations"]
    if s is None:
        if formations:
            erreurs.append(f"{e['uai']} : formations sans bloc selectivite")
        continue
    controles = [
        (s["nb_formations"], len(formations), "nb_formations"),
        (s["capacite_totale"], sum(f["parcoursup"]["capacite"] or 0 for f in formations), "capacite"),
        (s["nb_candidats_total"], sum(f["parcoursup"]["nb_candidats"] or 0 for f in formations), "candidats"),
        (s["nb_propositions_total"], sum(f["parcoursup"]["nb_propositions"] or 0 for f in formations), "propositions"),
    ]
    for attendu, calcule, nom in controles:
        if attendu != calcule:
            incoherents += 1
            erreurs.append(f"{e['uai']} : {nom} etablissement={attendu} != somme des formations={calcule}")
print(f"  Sommes etablissement vs formations : {'OK' if not incoherents else str(incoherents) + ' ecart(s)'}")

for e in etabs:
    c = e["couverture"]
    for cle, bloc in [("parcoursup", "selectivite"), ("insersup", "insertion"),
                      ("sise", "diplomes"), ("loyers", "marche_locatif")]:
        if c[cle] != (e[bloc] is not None):
            erreurs.append(f"{e['uai']} : couverture.{cle} incoherente avec le bloc {bloc}")
    if c["coordonnees"] != (e["identite"]["latitude"] is not None):
        erreurs.append(f"{e['uai']} : couverture.coordonnees incoherente")
    if e["identite"]["nom"] is None:
        erreurs.append(f"{e['uai']} : nom manquant")
print("  Couverture coherente avec les blocs : verifie")

# ---------------------------------------------------------------------------
print("\n3. GEOJSON")
avec_coords = {e["uai"]: e for e in etabs if e["identite"]["latitude"] is not None}
points = {f["properties"]["uai"]: f for f in geojson["features"]}
if set(points) != set(avec_coords):
    erreurs.append(f"GeoJSON : {len(points)} points pour {len(avec_coords)} etablissements avec coordonnees")
else:
    for u, f in points.items():
        lon, lat = f["geometry"]["coordinates"]
        i = avec_coords[u]["identite"]
        if (lon, lat) != (i["longitude"], i["latitude"]):
            erreurs.append(f"GeoJSON : coordonnees differentes pour {u}")
    print(f"  OK : {len(points)} points identiques au JSON")

# ---------------------------------------------------------------------------
print("\n4. COUVERTURE (a citer dans la discussion critique)")
n = len(etabs)
for cle in ["referentiel", "parcoursup", "insersup", "sise", "loyers", "coordonnees"]:
    k = sum(e["couverture"][cle] for e in etabs)
    print(f"  {cle:<12} {k:>4} / {n}  ({k / n:.0%})")
complets = sum(all(e["couverture"][c] for c in ["parcoursup", "insersup", "sise", "loyers"]) for e in etabs)
print(f"  les 4 blocs  {complets:>4} / {n}  ({complets / n:.0%})")

formations = [f for e in etabs for f in e["formations"]]
niveaux = Counter(f["niveau_appariement"] for f in formations)
print(f"\n  Formations : {len(formations)}")
for cle, k in niveaux.items():
    print(f"    appariement {cle:<14} {k:>5}  ({k / len(formations):.0%})")
statuts = Counter(f["discipline"]["statut_association"] for f in formations)
print("    statuts de discipline :", dict(statuts))

# ---------------------------------------------------------------------------
print("\nRESULTAT")
if erreurs:
    for e in erreurs[:30]:
        print("  ERREUR", e)
    if len(erreurs) > 30:
        print(f"  ... et {len(erreurs) - 30} autres")
    sys.exit(1)
print("  Tout est coherent.")
