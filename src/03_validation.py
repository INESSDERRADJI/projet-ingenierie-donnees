"""
03_validation.py : etape 3 du pipeline.
Verifie le JSON avec son schema et controle qu'il est coherent avec le GeoJSON (sortie 1 si probleme).
"""

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from communes_declarees import codes_uniques, normaliser_commune

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit("Module manquant : pip install jsonschema")

racine_projet = Path(__file__).resolve().parents[1]
dossier = racine_projet / "output"
dossier_intermediaire = racine_projet / "data" / "intermediate"


# lit un fichier JSON du dossier output
def charger(nom):
    with open(dossier / nom, encoding="utf-8") as f:
        return json.load(f)


# chargement des fichiers
dataset = charger("dataset_enseignement_superieur_2022.json")
schema = charger("schema_dataset.json")
geojson = charger("etablissements_2022.geojson")
etabs = dataset["etablissements"]
erreurs = []

# 1. validation par le schema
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

# 2. coherence entre les niveaux
print("\n2. COHERENCE ENTRE LES NIVEAUX")
uai = [e["uai"] for e in etabs]
if len(uai) != len(set(uai)):
    erreurs.append("UAI en double dans le dataset")
else:
    print(f"  OK : {len(uai)} UAI uniques")

# les codes de formation doivent etre uniques
codes_formations = [f["code_formation"] for e in etabs for f in e["formations"]]
if len(codes_formations) != len(set(codes_formations)):
    erreurs.append("code_formation present dans plusieurs etablissements")
else:
    print(f"  OK : {len(codes_formations)} formations, codes uniques")

# les sommes des formations doivent egaler celles de l'etablissement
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

# un bloc existe seulement si la source couvre l'etablissement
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

# 3. ratio loyer / salaire par discipline
print("\n3. RATIO LOYER / SALAIRE DISCIPLINAIRE")
# loyers par commune
with (dossier_intermediaire / "loyers_communes.csv").open(encoding="utf-8-sig", newline="") as fichier:
    loyers = {
        r["code_commune"]: float(r["loyer_1_2_pieces"])
        for r in csv.DictReader(fichier, delimiter=";") if r["loyer_1_2_pieces"]
    }
# salaires par etablissement et discipline
with (dossier_intermediaire / "insersup_uai_secteur.csv").open(encoding="utf-8-sig", newline="") as fichier:
    salaires = {
        (r["uai_principal"], r["code_secteur_disciplinaire"]): float(r["salaire_median_12m_pondere"])
        for r in csv.DictReader(fichier, delimiter=";") if r["salaire_median_12m_pondere"]
    }

# verifie la table des preuves (empreinte SHA-256)
meta_geo = dataset["metadonnees"]["geographie_inference"]
with (racine_projet / meta_geo["fichier_preuves"]).open("rb") as fichier:
    if hashlib.file_digest(fichier, "sha256").hexdigest() != meta_geo["sha256_preuves"]:
        erreurs.append("Empreinte de la table des preuves geographiques incorrecte")
with (dossier_intermediaire / "communes_inferees_cog_2022.csv").open(encoding="utf-8-sig", newline="") as fichier:
    preuves = {r["uai"]: r for r in csv.DictReader(fichier, delimiter=";")}
# un code commune infere doit avoir une preuve
for e in etabs:
    identite = e["identite"]
    code = identite["code_commune"]
    origine = identite["provenance"]["origine_code_commune"]
    if (code is None) != (origine is None):
        erreurs.append(f"{e['uai']} : code commune et provenance incoherents")
    if origine == "inference_cog_2022":
        p = preuves.get(e["uai"])
        if not p or code != p["code_commune"] or code not in loyers or not e["couverture"]["loyers"] or any(
            identite[cle] != p[cle] for cle in ("commune", "code_departement")
        ) or any(identite[axe] != float(p[axe]) for axe in ("latitude", "longitude")):
            erreurs.append(f"{e['uai']} : code commune infere sans preuve concordante")

# le ratio doit etre recalcule a l'identique
nb_ratios = 0
for e in etabs:
    loyer = loyers.get(e["identite"]["code_commune"])
    for f in e["formations"]:
        salaire = salaires.get((e["uai"], f["discipline"]["code"]))
        attendu = None
        if loyer is not None and salaire is not None and salaire > 0:
            attendu = {
                "part_loyer_salaire_discipline_pct": round(100 * (loyer * 30) / salaire, 1),
                "provenance": {"source": "loyers+insersup", "annee": 2022, "methode": "ratio_loyer_salaire_discipline"},
            }
        ratio = f["ratio_loyer_salaire_discipline"]
        if ratio != attendu:
            erreurs.append(f"{f['code_formation']} : ratio disciplinaire ou provenance incorrects")
        nb_ratios += ratio is not None
print(f"  {nb_ratios} ratios renseignes, {len(codes_formations) - nb_ratios} valeurs null")

# 4. coherence avec le GeoJSON
with (racine_projet / "data/raw/fr-esr-parcoursup_2022.csv").open(encoding="utf-8-sig", newline="") as fichier:
    sources = {r["cod_aff_form"]: r for r in csv.DictReader(fichier, delimiter=";")}
if set(sources) != set(codes_formations) or len(sources) != 13644:
    erreurs.append("Perte de formations Parcoursup 2022")
paysage = {e["identite"]["id_paysage"]: e["uai"] for e in etabs if e["identite"]["id_paysage"]}
communes = codes_uniques(racine_projet, meta_geo["cog"]["sha256"])
for e in etabs:
    contexte = e["loyers_commune_declaree"]
    if contexte:
        code = contexte["code_commune"]
        if e["identite"]["code_commune"] or code not in loyers or (
            contexte["loyer_studio_30m2_estime_eur"] != round(loyers[code] * 30)
        ):
            erreurs.append(f"{e['uai']} : contexte locatif incorrect")
    for f in e["formations"]:
        r = sources[f["code_formation"]]
        parent = paysage.get(r["etablissement_id_paysage"])
        if (f["uai_source"] != r["Code UAI de l'établissement"]
                or f["etablissement_id_paysage"] != (r["etablissement_id_paysage"] or None)
                or f["composante_id_paysage"] != (r["composante_id_paysage"] or None)
                or f["uai_institution"] != (parent if parent != e["uai"] else None)):
            erreurs.append(f"{f['code_formation']} : rattachement incorrect")
        if contexte and (normaliser_commune(f["commune"]) != normaliser_commune(contexte["nom_commune"]) or
                         communes.get((normaliser_commune(f["commune"]), e["identite"]["code_departement"])) != code):
            erreurs.append(f"{f['code_formation']} : commune declaree incoherente")
        p = f["parcoursup"]
        pression = round(p["nb_candidats"] / p["capacite"], 2) if (p["capacite"] or 0) > 0 and p["nb_candidats"] is not None else None
        if p["pression"] != pression:
            erreurs.append(f"{f['code_formation']} : pression incorrecte")

print("\n4. GEOJSON")
hors_carte = geojson["sans_point"]
if sorted(p["uai"] for p in hors_carte) != sorted(e["uai"] for e in etabs if not e["couverture"]["coordonnees"]):
    erreurs.append("Liste des etablissements sans coordonnees incorrecte")
par_uai = {e["uai"]: e for e in etabs}
for p in hors_carte + [f["properties"] for f in geojson["features"]]:
    e = par_uai[p["uai"]]
    for bloc, cles in [
        ("insertion", ("taux_emploi_12m_pondere", "taux_emploi_stable_12m_pondere", "salaire_median_12m_pondere")),
        ("diplomes", ("nb_diplomes",)),
        ("selectivite", ("pression_globale", "taux_acces_pondere_pct", "statut_parcoursup")),
        ("indicateurs_calcules", ("loyer_studio_30m2_estime_eur",)),
    ]:
        for cle in cles:
            if p[cle] != (e[bloc] or {}).get(cle):
                erreurs.append(f"{p['uai']} : {cle} different du JSON")
    if p["loyers_commune_declaree"] != e["loyers_commune_declaree"]:
        erreurs.append(f"{p['uai']} : contexte locatif different")
# etablissements avec coordonnees, points du GeoJSON
avec_coords = {e["uai"]: e for e in etabs if e["identite"]["latitude"] is not None}
points = {f["properties"]["uai"]: f for f in geojson["features"]}
# pas de doublon dans le GeoJSON
if len(points) != len(geojson["features"]):
    erreurs.append("GeoJSON : UAI en double")
if set(points) != set(avec_coords):
    erreurs.append(f"GeoJSON : {len(points)} points pour {len(avec_coords)} etablissements avec coordonnees")
else:
    for u, f in points.items():
        lon, lat = f["geometry"]["coordinates"]
        i = avec_coords[u]["identite"]
        if (lon, lat) != (i["longitude"], i["latitude"]):
            erreurs.append(f"GeoJSON : coordonnees differentes pour {u}")
        fiches = f["properties"]["formations"]
        formations_json = avec_coords[u]["formations"]
        if [fiche["code_formation"] for fiche in fiches] != [formation["code_formation"] for formation in formations_json]:
            erreurs.append(f"GeoJSON : liste des formations differente pour {u}")
            continue
        for fiche, formation in zip(fiches, formations_json):
            insertion = formation["insertion_discipline"] or {}
            diplome = formation["diplomes_discipline"] or {}
            ratio = formation["ratio_loyer_salaire_discipline"] or {}
            attendu = {
                **{cle: formation[cle] for cle in ("code_formation", "filiere", "type_formation", "specialite")},
                **{cle: formation[cle] for cle in ("uai_source", "uai_institution", "composante_id_paysage", "etablissement_id_paysage", "commune", "selectivite")},
                "discipline": formation["discipline"]["libelle"],
                "pression": formation["parcoursup"]["pression"],
                "nb_propositions": formation["parcoursup"]["nb_propositions"],
                "code_secteur_disciplinaire": formation["discipline"]["code"],
                **{cle: formation["parcoursup"][cle] for cle in ("capacite", "nb_candidats", "taux_acces_pct")},
                **{cle: insertion.get(cle) for cle in (
                    "taux_emploi_12m_pondere", "taux_emploi_stable_12m_pondere", "salaire_median_12m_pondere"
                )},
                "nb_diplomes_discipline": diplome.get("nb_diplomes"),
                "part_loyer_salaire_discipline_pct": ratio.get("part_loyer_salaire_discipline_pct"),
            }
            if fiche != attendu:
                erreurs.append(f"GeoJSON : donnees differentes pour la formation {fiche['code_formation']}")
        identite = avec_coords[u]["identite"]
        if (f["properties"]["code_commune"], f["properties"]["origine_code_commune"]) != (
            identite["code_commune"], identite["provenance"]["origine_code_commune"]
        ):
            erreurs.append(f"GeoJSON : provenance du code commune differente pour {u}")
        loyers_json = avec_coords[u]["marche_locatif"] or {}
        for cle in ("loyer_1_2_pieces_eur_m2", "loyer_3_pieces_plus_eur_m2"):
            if f["properties"].get(cle) != loyers_json.get(cle):
                erreurs.append(f"GeoJSON : {cle} different pour {u}")
        studio = (avec_coords[u]["indicateurs_calcules"] or {}).get("loyer_studio_30m2_estime_eur")
        if f["properties"].get("loyer_studio_30m2_estime_eur") != studio:
            erreurs.append(f"GeoJSON : loyer studio different pour {u}")
    print(f"  {len(points)} points et leurs formations controles")

# 5. couverture (pour la discussion critique)
print("\n5. COUVERTURE (a citer dans la discussion critique)")
# part des etablissements couverts par chaque source
n = len(etabs)
for cle in ["referentiel", "parcoursup", "insersup", "sise", "loyers", "coordonnees"]:
    k = sum(e["couverture"][cle] for e in etabs)
    print(f"  {cle:<12} {k:>4} / {n}  ({k / n:.0%})")
complets = sum(all(e["couverture"][c] for c in ["parcoursup", "insersup", "sise", "loyers"]) for e in etabs)
print(f"  les 4 blocs  {complets:>4} / {n}  ({complets / n:.0%})")

# repartition des formations
formations = [f for e in etabs for f in e["formations"]]
niveaux = Counter(f["niveau_appariement"] for f in formations)
print(f"\n  Formations : {len(formations)}")
for cle, k in niveaux.items():
    print(f"    appariement {cle:<14} {k:>5}  ({k / len(formations):.0%})")
statuts = Counter(f["discipline"]["statut_association"] for f in formations)
print("    statuts de discipline :", dict(statuts))

# resultat final
print("\nRESULTAT")
if erreurs:
    for e in erreurs[:30]:
        print("  ERREUR", e)
    if len(erreurs) > 30:
        print(f"  ... et {len(erreurs) - 30} autres")
    sys.exit(1)
print("  Tout est coherent.")
