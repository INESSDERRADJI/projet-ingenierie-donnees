"""
02_jointures_json.py
====================
ETAPE 2 : joindre les sources et produire le dataset final.

Unite centrale : l'ETABLISSEMENT (UAI principal). Chaque etablissement contient
  - son identite (referentiel, avec complements SISE / InserSup / Parcoursup si absent),
  - un bloc selectivite (Parcoursup), insertion (InserSup), diplomes (SISE),
    marche locatif (Carte des loyers), des indicateurs calcules,
  - la liste de ses formations Parcoursup, avec les indicateurs InserSup/SISE de leur
    discipline quand l'association a pu etre faite (niveau_appariement = "discipline").

Perimetre : etablissements presents dans le referentiel, InserSup ou SISE.
Les etablissements presents UNIQUEMENT dans Parcoursup (surtout des lycees avec BTS,
CPGE...) sont ecrits a part dans hors_perimetre_parcoursup.csv
(mettre INCLURE_PARCOURSUP_SEUL = True pour les integrer au JSON).

Entrees  : data/intermediate/ et data/harmonized/referentiel_harmonise.csv
Sorties dans output/ : dataset_enseignement_superieur_2022.json
           schema_dataset.json
           etablissements_2022.geojson   (version legere pour la carte)
           hors_perimetre_parcoursup.csv (vide si le perimetre est elargi)
           rapport_jointures.txt
"""

import json
import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

racine_projet = Path(__file__).resolve().parents[1]
dossier_harmonise = racine_projet / "data" / "harmonized"
dossier_intermediaire = racine_projet / "data" / "intermediate"
dossier_sortie = racine_projet / "output"

# ---------------------------------------------------------------------------
# Parametres
# ---------------------------------------------------------------------------
INCLURE_PARCOURSUP_SEUL = True   # True : garder aussi les etablissements Parcoursup seul
SURFACE_STUDIO_M2 = 30            # hypothese pour l'indicateur loyer_studio_30m2_estime
ANNEE = 2022
VERSION = "1.2"

METADONNEES = {
    "titre": "Etablissements de l'enseignement superieur francais : selectivite, "
             "insertion professionnelle et marche locatif local (2022)",
    "description": (
        "Jeu de donnees original construit en croisant cinq sources ouvertes. "
        "Chaque etablissement (UAI principal) regroupe son identite, sa selectivite "
        "(Parcoursup), l'insertion de ses diplomes (InserSup), ses diplomes delivres "
        "(SISE), les loyers d'annonce de sa commune (Carte des loyers) et ses formations."
    ),
    "version": VERSION,
    "date_generation": date.today().isoformat(),
    "annee_reference": ANNEE,
    "langue": "fr",
    "auteurs": [
        "Iness Yasmine Derradji", "Lynda Ankour", "Hiba Essarhir",
        "Arris Aberkane", "Mehdi Serraj", "Oguz-Kanat Koca",
    ],
    "licence_dataset": "Licence Ouverte Etalab 2.0",
    "sources": [
        {
            "id": "referentiel",
            "nom": "Referentiel des etablissements d'enseignement superieur",
            "url": "https://data.enseignementsup-recherche.gouv.fr/explore/dataset/"
                   "fr-esr-principaux-etablissements-enseignement-superieur/",
            "licence": "Licence Ouverte / Open Licence version 2.0",
            "fichier_harmonise": "referentiel_harmonise.csv",
        },
        {
            "id": "parcoursup",
            "nom": "Parcoursup - formations proposees (session 2022)",
            "url": "https://data.enseignementsup-recherche.gouv.fr/explore/dataset/fr-esr-parcoursup/",
            "licence": "Licence Ouverte / Open Licence version 2.0",
            "fichier_harmonise": "parcoursup_2022_harmonise.csv",
        },
        {
            "id": "insersup",
            "nom": "InserSup - insertion professionnelle des diplomes (promotion 2022)",
            "url": "https://data.enseignementsup-recherche.gouv.fr/explore/dataset/fr-esr-insersup/",
            "licence": "Licence Ouverte / Open Licence version 2.0",
            "fichier_harmonise": "insersup_2022_harmonise.csv",
        },
        {
            "id": "sise",
            "nom": "SISE - diplomes delivres dans les etablissements publics (2021-22)",
            "url": "https://data.enseignementsup-recherche.gouv.fr/explore/dataset/"
                   "fr_esr_sise_diplomes_delivres_esr_public/",
            "licence": "Licence Ouverte / Open Licence version 2.0",
            "fichier_harmonise": "sise_2022_harmonise.csv",
        },
        {
            "id": "loyers",
            "nom": "Carte des loyers - indicateurs de loyers d'annonce par commune (2022)",
            "url": "https://www.data.gouv.fr/datasets/"
                   "carte-des-loyers-indicateurs-de-loyers-dannonce-par-commune-en-2022",
            "licence": "Licence Ouverte / Open Licence version 2.0",
            "fichier_harmonise": "loyers_2022_harmonise.csv",
        },
    ],
    "geographie_inference": {
        "millesime": 2022,
        "fichier_preuves": "data/intermediate/communes_inferees_cog_2022.csv",
        "sha256_preuves": "b0a6407916b0faf9c85c62a07a9ff347dc2e8ac4baafbf19b9e1df5267e3c5f2",
        "cog": {
            "producteur": "Insee",
            "url": "https://www.insee.fr/fr/information/6051727",
            "ressource": "https://www.insee.fr/fr/statistiques/fichier/6051727/commune_2022.csv",
            "licence": "Licence Ouverte / Open Licence",
            "sha256": "c576ef15577bb388e187723c64240913065d95b31dcbdf491ac49c114b35fcc1",
        },
        "contours": {
            "producteur": "Sandre, d'apres ADMIN EXPRESS COG 2022 (IGN)",
            "url": "https://www.data.gouv.fr/datasets/communes-administratives-au-1er-janvier-2022",
            "ressource": "https://services.sandre.eaufrance.fr/telechargement/geo/COM/Commune/2022/Commune2022_FRA-geojson.zip",
            "licence": "Licence Ouverte / Open Licence version 2.0",
            "sha256": "d9131fb2b0058c856e14b9490d17d61bcc2f192251ebee04564dbb9bc79cf7ec",
        },
    },
    "methodes": {
        "rattachement_uai": "Les UAI secondaires sont ramenes a l'UAI principal avec la table "
                            "de correspondance construite a partir du referentiel.",
        "agregation_parcoursup": "Agregation des formations de l'etablissement : capacite, candidats "
                                 "et propositions sommes ; pression = candidats / capacite ; taux "
                                 "d'acces = moyenne ponderee par le nombre de candidats.",
        "couverture_insersup": "Effectifs InserSup et effectifs couverts a 12 mois par etablissement.",
        "moyenne_ponderee_insersup": "Taux et salaires medians ponderes par le nombre de sortants, "
                                     "par secteur disciplinaire ou type de diplome. Le salaire est une moyenne "
                                     "ponderee de medianes.",
        "somme_sise": "Somme des diplomes delivres ; parts calculees sur les lignes dont l'effectif est renseigne.",
        "jointure_code_commune": "Jointure sur le code commune INSEE fourni par le referentiel "
                                 "ou SISE. A defaut, code infere uniquement si verifie.",
        "inference_code_commune": (
            "Le couple exact nom de commune et departement doit identifier un code unique "
            "dans les loyers et le COG 2022. Le point de l'etablissement et tous les points des "
            "formations doivent etre strictement a l'interieur du meme contour communal 2022. "
            "Le code fourni prime toujours. Les cas non verifies restent sans code."
        ),
        "correspondance_disciplines": "Association automatique Parcoursup <-> secteur disciplinaire "
                                      "InserSup/SISE (intitules identiques + dictionnaire d'equivalences). "
                                      "Aucune association manuelle ; les cas ambigus restent sans code.",
        "ratio_loyer_salaire_discipline": (
            "100 x loyer mensuel estime du studio de 30 m2 / salaire mensuel net EQTP a 12 mois. "
            "Le loyer provient de la commune de reference de l'etablissement et peut differer "
            "de celui du site de formation. Le salaire est une moyenne ponderee de medianes "
            "sur le couple UAI principal et secteur disciplinaire. Le calcul utilise les valeurs "
            "non arrondies. Il est absent si le loyer manque ou si le salaire manque ou est non positif."
        ),
        "calcul_loyer_studio": f"loyer_studio_30m2_estime = loyer 1-2 pieces (EUR/m2) x {SURFACE_STUDIO_M2} m2 "
                               "(hypothese). Indicateur illustratif.",
    },
    "limites_connues": [
        "Parcoursup : session 2022. SISE : diplomes delivres en 2021-2022. "
        "InserSup : promotion 2022, insertion observee a 12 mois. Carte des loyers : millesime 2022.",
        "Les formations et les diplomes relevent de cohortes et de perimetres differents. "
        "Les jointures disciplinaires associent un secteur dans un etablissement, sans equivalence de diplome.",
        "Les taux InserSup ponderes sont des indicateurs descriptifs par discipline ou type de diplome.",
        "Les loyers sont des loyers d'annonce par commune, pas par etablissement.",
        "Le matching des disciplines est automatique et volontairement prudent : beaucoup de formations "
        "Parcoursup n'ont pas de code discipline.",
        "Le referentiel ne couvre qu'une partie des etablissements ; certaines identites sont completees "
        "depuis SISE, InserSup ou Parcoursup (champ identite.provenance).",
        "Les coordonnees d'un etablissement sans entree dans le referentiel proviennent du site le plus "
        "frequent de ses formations Parcoursup.",
    ],
}

# ---------------------------------------------------------------------------
# Outils
# ---------------------------------------------------------------------------
lignes_rapport = []


def log(texte=""):
    print(texte)
    lignes_rapport.append(texte)


def lire(chemin, texte=()):
    """Lit un CSV ; toutes les colonnes sont numeriques sauf celles listees dans `texte`."""
    df = pd.read_csv(chemin, sep=";", encoding="utf-8-sig", dtype=str)
    for c in df.columns:
        if c not in texte:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def prefixer(df, prefixe, cle="uai_principal"):
    df = df.rename(columns={cle: "uai"})
    return df.rename(columns={c: prefixe + c for c in df.columns if c != "uai"})


def joindre(base, table, nom, gauche="uai", droite="uai", validation="one_to_one"):
    """Jointure gauche controlee : le nombre de lignes ne doit pas changer."""
    marqueur = f"present_{nom}"
    table = table.assign(**{marqueur: True})
    avant = len(base)
    res = base.merge(table, left_on=gauche, right_on=droite, how="left", validate=validation)
    if droite != gauche:
        res = res.drop(columns=[droite])
    if len(res) != avant:
        raise ValueError(f"Jointure {nom} : {avant} -> {len(res)} lignes (doublons de cle)")
    res[marqueur] = res[marqueur].eq(True)
    trouves = int(res[marqueur].sum())
    log(f"  {nom:<22} {avant} -> {len(res)} lignes | {trouves} correspondances "
        f"({trouves / avant:.1%}) | {avant - trouves} sans correspondance")
    return res


def coalescer(base, nom, candidats):
    """Remplit base[nom] avec la premiere valeur disponible parmi `candidats`
    [(source, colonne), ...] et garde la source dans base[nom + '_source']."""
    valeur = pd.Series([None] * len(base), index=base.index, dtype="object")
    source = pd.Series([None] * len(base), index=base.index, dtype="object")
    for src, col in candidats:
        masque = valeur.isna() & base[col].notna()
        valeur[masque] = base.loc[masque, col].astype(object)
        source[masque] = src
    base[nom] = valeur
    base[nom + "_source"] = source


def v(x, nd=None):
    """Valeur JSON : NaN -> None, types numpy -> types Python, arrondi optionnel."""
    if x is None or (not isinstance(x, (list, dict)) and pd.isna(x)):
        return None
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return round(float(x), nd) if nd is not None else float(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def vi(x):
    """Entier JSON ou None."""
    x = v(x)
    return None if x is None else int(round(x))


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ---------------------------------------------------------------------------
# 1. Lecture
# ---------------------------------------------------------------------------
log("=" * 70)
log(f"RAPPORT DE JOINTURES - genere le {date.today().isoformat()}")
log("=" * 70)
log("\n1. LECTURE DES FICHIERS")

ref = lire(dossier_harmonise / "referentiel_harmonise.csv", texte=[
    "code_uai", "code_uai_2", "anciens_uai", "id_paysage", "etablissement", "nom_court", "sigle",
    "type_etablissement", "statut_etablissement", "statut_juridique", "site_web", "code_commune",
    "commune", "code_departement", "departement", "code_region", "region", "adresse", "code_postal",
])
ps = lire(dossier_intermediaire / "etab_parcoursup.csv", texte=[
    "uai_principal", "nom", "commune", "code_departement", "departement", "region",
    "statut_parcoursup", "types_formation",
])
ins = lire(dossier_intermediaire / "etab_insersup.csv", texte=["uai_principal", "nom", "region", "code_region"])
ins_type = lire(dossier_intermediaire / "etab_insersup_par_type.csv", texte=["uai_principal", "type_diplome"])
si = lire(dossier_intermediaire / "etab_sise.csv", texte=[
    "uai_principal", "nom", "type_etablissement", "region", "code_region",
    "commune", "code_commune", "departement",
])
si_niveau = lire(dossier_intermediaire / "etab_sise_par_niveau.csv", texte=["uai_principal", "regroupement_diplome"])
loyers = lire(dossier_intermediaire / "loyers_communes.csv", texte=["code_commune", "nom_commune"])
# Ces deux caracteres Windows-1252 ont ete lus comme des controles Latin-1.
loyers["nom_commune"] = loyers["nom_commune"].str.translate({0x8C: "\u0152", 0x9C: "\u0153"})
libelles = lire(dossier_intermediaire / "libelles_disciplines.csv", texte=["code_secteur_disciplinaire", "libelle"])
formations = lire(dossier_intermediaire / "formations_parcoursup.csv", texte=[
    "uai_principal", "code_uai", "code_formation", "filiere", "type_formation",
    "specialite_formation", "selectivite", "statut_etablissement", "commune", "code_departement",
    "departement", "region", "code_secteur_disciplinaire", "disciplines_possibles", "statut_discipline",
])
f_ins = lire(dossier_intermediaire / "insersup_uai_secteur.csv", texte=["uai_principal", "code_secteur_disciplinaire"])
f_si = lire(dossier_intermediaire / "sise_uai_secteur.csv", texte=["uai_principal", "code_secteur_disciplinaire"])

log(f"  Referentiel {len(ref)} | Parcoursup {len(ps)} etab. ({len(formations)} formations) | "
    f"InserSup {len(ins)} | SISE {len(si)} | Loyers {len(loyers)} communes")

ref = ref.rename(columns={"code_uai": "uai"})
assert not ref["uai"].duplicated().any(), "UAI en double dans le referentiel"
ref["uai_secondaire"] = ref["code_uai_2"]
ref = ref.drop(columns=["code_uai_2"])
ref = ref.add_prefix("ref_").rename(columns={"ref_uai": "uai"})
ps, ins, si = prefixer(ps, "ps_"), prefixer(ins, "is_"), prefixer(si, "si_")

# ---------------------------------------------------------------------------
# 2. Perimetre
# ---------------------------------------------------------------------------
log("\n2. PERIMETRE")
uai_ref, uai_is, uai_si, uai_ps = set(ref["uai"]), set(ins["uai"]), set(si["uai"]), set(ps["uai"])
perimetre = uai_ref | uai_is | uai_si
hors_perimetre = uai_ps - perimetre
log(f"  Etablissements dans le perimetre (referentiel U InserSup U SISE) : {len(perimetre)}")
log(f"    dont dans Parcoursup : {len(perimetre & uai_ps)}")
log(f"  Etablissements Parcoursup seul (hors perimetre) : {len(hors_perimetre)}")
if INCLURE_PARCOURSUP_SEUL:
    perimetre = perimetre | hors_perimetre
    log(f"  -> INCLURE_PARCOURSUP_SEUL = True : perimetre porte a {len(perimetre)}")
hp = ps[~ps["uai"].isin(perimetre)]
hp.to_csv(dossier_sortie / "hors_perimetre_parcoursup.csv", sep=";", index=False, encoding="utf-8-sig")
log(f"  -> hors_perimetre_parcoursup.csv : {len(hp)} lignes pour le perimetre effectif")

# ---------------------------------------------------------------------------
# 3. Jointures au niveau etablissement
# ---------------------------------------------------------------------------
log("\n3. JOINTURES ETABLISSEMENT (partant de la liste des UAI du perimetre)")
base = pd.DataFrame({"uai": sorted(perimetre)})
log(f"  base                   {len(base)} lignes")
base = joindre(base, ref, "referentiel")
base = joindre(base, ps, "parcoursup")
base = joindre(base, ins, "insersup")
base = joindre(base, si, "sise")

# Coordonnees : on n'utilise une source que si latitude ET longitude sont toutes les deux presentes
for lat, lon, nom in [("ref_latitude", "ref_longitude", "referentiel"), ("ps_lat", "ps_lon", "parcoursup")]:
    incomplets = base[lat].isna() != base[lon].isna()
    if incomplets.any():
        log(f"  Coordonnees incompletes ({nom}) ignorees pour {int(incomplets.sum())} etablissement(s) : "
            + ", ".join(base.loc[incomplets, "uai"]))
        base.loc[incomplets, [lat, lon]] = np.nan

# Identite : referentiel d'abord, puis complements
coalescer(base, "nom", [("referentiel", "ref_etablissement"), ("sise", "si_nom"),
                        ("insersup", "is_nom"), ("parcoursup", "ps_nom")])
coalescer(base, "type_etablissement", [("referentiel", "ref_type_etablissement"),
                                       ("sise", "si_type_etablissement")])
coalescer(base, "commune", [("referentiel", "ref_commune"), ("sise", "si_commune"),
                            ("parcoursup", "ps_commune")])
coalescer(base, "code_commune", [("referentiel", "ref_code_commune"), ("sise", "si_code_commune")])
coalescer(base, "code_departement", [("referentiel", "ref_code_departement"),
                                     ("parcoursup", "ps_code_departement")])
coalescer(base, "departement", [("referentiel", "ref_departement"), ("sise", "si_departement"),
                                ("parcoursup", "ps_departement")])
coalescer(base, "region", [("referentiel", "ref_region"), ("sise", "si_region"),
                           ("insersup", "is_region"), ("parcoursup", "ps_region")])
coalescer(base, "code_region", [("referentiel", "ref_code_region"), ("sise", "si_code_region"),
                                ("insersup", "is_code_region")])
coalescer(base, "latitude", [("referentiel", "ref_latitude"), ("parcoursup", "ps_lat")])
coalescer(base, "longitude", [("referentiel", "ref_longitude"), ("parcoursup", "ps_lon")])
base["latitude"] = pd.to_numeric(base["latitude"], errors="coerce")
base["longitude"] = pd.to_numeric(base["longitude"], errors="coerce")

# Completer les codes absents uniquement avec les correspondances GPS verifiees.
preuves = lire(
    dossier_intermediaire / "communes_inferees_cog_2022.csv",
    texte=["uai", "code_commune", "commune", "code_departement"],
).set_index("uai")
assert preuves.index.is_unique, "UAI en double dans les preuves geographiques"
candidats = preuves.reindex(base["uai"]).set_axis(base.index)
inference = (
    base["code_commune"].isna()
    & candidats["code_commune"].notna()
    & base["commune"].eq(candidats["commune"])
    & base["code_departement"].eq(candidats["code_departement"])
    & base["latitude"].sub(candidats["latitude"]).abs().le(0.00000051)
    & base["longitude"].sub(candidats["longitude"]).abs().le(0.00000051)
)
assert candidats.loc[inference, "code_commune"].isin(loyers["code_commune"]).all()
base.loc[inference, "code_commune"] = candidats.loc[inference, "code_commune"]
base.loc[inference, "code_commune_source"] = "inference_cog_2022"

# Loyers via le code commune
log("\n4. JOINTURE LOYERS (code commune)")
loyers = prefixer(loyers.rename(columns={"code_commune": "uai_principal"}), "loy_")
loyers = loyers.rename(columns={"uai": "code_commune"})
base = joindre(base, loyers, "loyers", gauche="code_commune", droite="code_commune",
               validation="many_to_one")
log(f"  Correspondances avec code infere : {int(inference.sum())}")
sans_commune = base["code_commune"].isna().sum()
log(f"  Etablissements sans code commune : {sans_commune}")
non_trouves = base[base["code_commune"].notna() & ~base["present_loyers"]]
if len(non_trouves):
    log("  Codes commune absents de la Carte des loyers : "
        + ", ".join(sorted(non_trouves["code_commune"].unique())))
    log("    (communes d'outre-mer ou etrangeres, non couvertes par la source)")

# Indicateurs calcules
base["loyer_studio_30m2_estime"] = base["loy_loyer_1_2_pieces"] * SURFACE_STUDIO_M2

# ---------------------------------------------------------------------------
# 5. Formations (niveau fin)
# ---------------------------------------------------------------------------
log("\n5. FORMATIONS ET INDICATEURS PAR DISCIPLINE")
formations = formations.rename(columns={"uai_principal": "uai"})
n_total = len(formations)
formations = formations[formations["uai"].isin(perimetre)].copy()
log(f"  Formations Parcoursup : {n_total} au total, {len(formations)} dans le perimetre")

f_ins = f_ins.rename(columns={"uai_principal": "uai"}).add_prefix("fi_").rename(
    columns={"fi_uai": "uai", "fi_code_secteur_disciplinaire": "code_secteur_disciplinaire"})
f_si = f_si.rename(columns={"uai_principal": "uai"}).add_prefix("fs_").rename(
    columns={"fs_uai": "uai", "fs_code_secteur_disciplinaire": "code_secteur_disciplinaire"})
cles_disc = ["uai", "code_secteur_disciplinaire"]


def joindre_discipline(df, table, nom):
    avant = len(df)
    marqueur = f"present_{nom}"
    res = df.merge(table.assign(**{marqueur: True}), on=cles_disc, how="left", validate="many_to_one")
    assert len(res) == avant, f"Jointure {nom} : doublons"
    res[marqueur] = res[marqueur].eq(True)
    n = int(res[marqueur].sum())
    log(f"  {nom:<22} {avant} -> {len(res)} lignes | {n} correspondances ({n / avant:.1%})")
    return res


formations = joindre_discipline(formations, f_ins, "insersup_discipline")
formations = joindre_discipline(formations, f_si, "sise_discipline")
formations = formations.merge(libelles, on="code_secteur_disciplinaire", how="left", validate="many_to_one")
formations["niveau_appariement"] = np.where(
    formations["present_insersup_discipline"] | formations["present_sise_discipline"],
    "discipline", "etablissement")
log("  Niveau d'appariement :")
for k, n in formations["niveau_appariement"].value_counts().items():
    log(f"    {k:<14} {n}")

# ---------------------------------------------------------------------------
# 6. Controles de coherence
# ---------------------------------------------------------------------------
log("\n6. CONTROLES")
assert not base["uai"].duplicated().any()
log(f"  UAI uniques dans le dataset : OK ({len(base)})")
log(f"  Couverture : referentiel {base['present_referentiel'].sum()} | "
    f"parcoursup {base['present_parcoursup'].sum()} | insersup {base['present_insersup'].sum()} | "
    f"sise {base['present_sise'].sum()} | loyers {base['present_loyers'].sum()}")
toutes = base[["present_parcoursup", "present_insersup", "present_sise", "present_loyers"]].all(axis=1)
log(f"  Etablissements avec les 4 blocs (selectivite, insertion, diplomes, loyers) : {int(toutes.sum())}")
log(f"  Etablissements sans coordonnees : {int(base['latitude'].isna().sum())}")

# Ecart entre coordonnees du referentiel et site Parcoursup (detecte les mauvais rattachements)
ecarts = []
communs = base.dropna(subset=["ref_latitude", "ref_longitude", "ps_lat", "ps_lon"])
for r in communs.itertuples():
    ecarts.append((haversine_km(r.ref_latitude, r.ref_longitude, r.ps_lat, r.ps_lon), r.uai, r.nom))
ecarts.sort(reverse=True)
if ecarts:
    gros = [e for e in ecarts if e[0] > 50]
    log(f"  Ecart referentiel/Parcoursup > 50 km : {len(gros)} etablissements sur {len(ecarts)} "
        "(souvent legitime : plusieurs sites)")
    for d, u, n in ecarts[:5]:
        log(f"    {d:7.0f} km  {u}  {n}")

# Coherence InserSup / SISE : meme ordre de grandeur ?
both = base[base["present_insersup"] & base["present_sise"]]
log(f"  Etablissements dans InserSup ET SISE : {len(both)}")
log("  (pas de controle numerique : sortants InserSup et diplomes SISE n'ont pas le meme perimetre)")

# ---------------------------------------------------------------------------
# 7. Construction du JSON
# ---------------------------------------------------------------------------
log("\n7. CONSTRUCTION DU JSON")


def prov(source, methode):
    return {"source": source, "annee": ANNEE, "methode": methode}


def bloc_identite(r):
    ref_ok = r["present_referentiel"]
    return {
        "nom": v(r["nom"]),
        "nom_court": v(r["ref_nom_court"]) if ref_ok else None,
        "sigle": v(r["ref_sigle"]) if ref_ok else None,
        "type_etablissement": v(r["type_etablissement"]),
        "statut": v(r["ref_statut_etablissement"]) if ref_ok else None,
        "statut_juridique": v(r["ref_statut_juridique"]) if ref_ok else None,
        "site_web": v(r["ref_site_web"]) if ref_ok else None,
        "id_paysage": v(r["ref_id_paysage"]) if ref_ok else None,
        "anciens_uai": v(r["ref_anciens_uai"]) if ref_ok else None,
        "uai_secondaire": v(r["ref_uai_secondaire"]) if ref_ok else None,
        "adresse": v(r["ref_adresse"]) if ref_ok else None,
        "code_postal": v(r["ref_code_postal"]) if ref_ok else None,
        "commune": v(r["commune"]),
        "code_commune": v(r["code_commune"]),
        "code_departement": v(r["code_departement"]),
        "departement": v(r["departement"]),
        "code_region": v(r["code_region"]),
        "region": v(r["region"]),
        "latitude": v(r["latitude"], 6),
        "longitude": v(r["longitude"], 6),
        "inscrits": {
            "2022_23": vi(r["ref_inscrits_2022_23"]) if ref_ok else None,
            "2023_24": vi(r["ref_inscrits_2023_24"]) if ref_ok else None,
            "2024_25": vi(r["ref_inscrits_2024_25"]) if ref_ok else None,
        },
        "provenance": {
            "source": "referentiel" if ref_ok else "complement",
            "methode": "rattachement_uai",
            "origine_nom": v(r["nom_source"]),
            "origine_commune": v(r["commune_source"]),
            "origine_code_commune": v(r["code_commune_source"]),
            "origine_coordonnees": v(r["latitude_source"]),
        },
    }


def bloc_selectivite(r):
    if not r["present_parcoursup"]:
        return None
    return {
        "nb_formations": vi(r["ps_nb_formations"]),
        "nb_formations_selectives": vi(r["ps_nb_formations_selectives"]),
        "part_formations_selectives_pct": v(r["ps_part_formations_selectives_pct"], 1),
        "capacite_totale": vi(r["ps_capacite_totale"]),
        "nb_candidats_total": vi(r["ps_nb_candidats_total"]),
        "nb_propositions_total": vi(r["ps_nb_propositions_total"]),
        "pression_globale": v(r["ps_pression_globale"], 2),
        "taux_acces_pondere_pct": v(r["ps_taux_acces_pondere_pct"], 1),
        "statut_parcoursup": v(r["ps_statut_parcoursup"]),
        "formations_par_type": json.loads(r["ps_types_formation"]),
        "provenance": prov("parcoursup", "agregation_parcoursup"),
    }


def bloc_insertion(r, types_is):
    if not r["present_insersup"]:
        return None
    return {
        "nb_lignes_source": vi(r["is_nb_lignes_insersup"]),
        "nb_diplomes_distincts": vi(r["is_nb_diplomes_distincts"]),
        "nb_sortants_6m": vi(r["is_nb_sortants_6m"]),
        "nb_sortants_12m": vi(r["is_nb_sortants_12m"]),
        "nb_sortants_12m_avec_taux": vi(r["is_nb_sortants_12m_avec_taux"]),
        "nb_sortants_12m_avec_salaire": vi(r["is_nb_sortants_12m_avec_salaire"]),
        "par_type_diplome": types_is.get(r["uai"], []),
        "provenance": prov("insersup", "couverture_insersup"),
    }


def bloc_diplomes(r, niveaux_si):
    if not r["present_sise"]:
        return None
    return {
        "nb_lignes_source": vi(r["si_nb_lignes_sise"]),
        "nb_diplomes": vi(r["si_nb_diplomes"]),
        "nb_diplomes_femmes": vi(r["si_nb_diplomes_femmes"]),
        "part_femmes_pct": v(r["si_part_femmes_pct"], 1),
        "nb_diplomes_internationaux": vi(r["si_nb_diplomes_internationaux"]),
        "part_internationaux_pct": v(r["si_part_internationaux_pct"], 1),
        "par_niveau": niveaux_si.get(r["uai"], {}),
        "provenance": prov("sise", "somme_sise"),
    }


def bloc_loyers(r):
    if not r["present_loyers"]:
        return None
    return {
        "code_commune": v(r["code_commune"]),
        "nom_commune": v(r["loy_nom_commune"]),
        "loyer_1_2_pieces_eur_m2": v(r["loy_loyer_1_2_pieces"], 2),
        "loyer_3_pieces_plus_eur_m2": v(r["loy_loyer_3_pieces_plus"], 2),
        "provenance": prov("loyers", "jointure_code_commune"),
    }


def bloc_calcules(r):
    studio = v(r["loyer_studio_30m2_estime"], 0)
    if studio is None:
        return None
    return {
        "loyer_studio_30m2_estime_eur": studio,
        "hypotheses": f"Surface de {SURFACE_STUDIO_M2} m2 et loyer au m2 des logements de 1 a 2 pieces.",
        "provenance": prov("loyers", "calcul_loyer_studio"),
    }


# Dictionnaires auxiliaires
types_is = {}
for r in ins_type.itertuples():
    types_is.setdefault(r.uai_principal, []).append({
        "type_diplome": r.type_diplome,
        "nb_sortants_12m": vi(r.nb_sortants_12m),
        "taux_emploi_12m_pondere": v(r.taux_emploi_12m_pondere, 1),
        "salaire_median_12m_pondere": v(r.salaire_median_12m_pondere, 0),
    })
niveaux_si = {}
for r in si_niveau.itertuples():
    niveaux_si.setdefault(r.uai_principal, {})[r.regroupement_diplome] = vi(r.nb_diplomes)


def bloc_formation(f, loyer_studio):
    code = v(f["code_secteur_disciplinaire"])
    possibles = v(f["disciplines_possibles"])
    discipline = {
        "code": code,
        "libelle": v(f["libelle"]),
        "statut_association": v(f["statut_discipline"]),
        "disciplines_possibles": [p.strip() for p in possibles.split("|")] if possibles else [],
        "provenance": prov("parcoursup+insersup+sise", "correspondance_disciplines"),
    }
    insertion = diplomes = None
    if f["present_insersup_discipline"]:
        insertion = {
            "nb_sortants_12m": vi(f["fi_nb_sortants_12m"]),
            "taux_emploi_12m_pondere": v(f["fi_taux_emploi_12m_pondere"], 1),
            "taux_emploi_stable_12m_pondere": v(f["fi_taux_emploi_stable_12m_pondere"], 1),
            "salaire_median_12m_pondere": v(f["fi_salaire_median_12m_pondere"], 0),
            "nb_lignes_source": vi(f["fi_nb_lignes_insersup"]),
            "provenance": prov("insersup", "moyenne_ponderee_insersup"),
        }
    if f["present_sise_discipline"]:
        diplomes = {
            "nb_diplomes": vi(f["fs_nb_diplomes"]),
            "part_femmes_pct": v(f["fs_part_femmes_pct"], 1),
            "nb_lignes_source": vi(f["fs_nb_lignes_sise"]),
            "provenance": prov("sise", "somme_sise"),
        }
    salaire = v(f["fi_salaire_median_12m_pondere"]) if insertion is not None else None
    ratio = None
    if loyer_studio is not None and salaire is not None and salaire > 0:
        ratio = {
            "part_loyer_salaire_discipline_pct": round(100 * loyer_studio / salaire, 1),
            "provenance": prov("loyers+insersup", "ratio_loyer_salaire_discipline"),
        }
    return {
        "code_formation": v(f["code_formation"]),
        "filiere": v(f["filiere"]),
        "type_formation": v(f["type_formation"]),
        "specialite": v(f["specialite_formation"]),
        "selectivite": v(f["selectivite"]),
        "commune": v(f["commune"]),
        "latitude": v(f["lat"], 6),
        "longitude": v(f["lon"], 6),
        "parcoursup": {
            "capacite": vi(f["capacite"]),
            "nb_candidats": vi(f["nb_candidats"]),
            "nb_propositions": vi(f["nb_propositions"]),
            "taux_acces_pct": v(f["taux_acces"], 1),
            "pression": v(f["pression"], 2),
            "provenance": prov("parcoursup", "rattachement_uai"),
        },
        "discipline": discipline,
        "niveau_appariement": f["niveau_appariement"],
        "insertion_discipline": insertion,
        "diplomes_discipline": diplomes,
        "ratio_loyer_salaire_discipline": ratio,
    }


loyers_studio_par_uai = base.set_index("uai")["loyer_studio_30m2_estime"].to_dict()
formations_par_uai = {}
for uai, groupe in formations.groupby("uai"):
    groupe = groupe.sort_values("code_formation")
    loyer_studio = v(loyers_studio_par_uai[uai])
    formations_par_uai[uai] = [bloc_formation(f, loyer_studio) for f in groupe.to_dict("records")]

etablissements = []
for r in base.to_dict("records"):
    liste = formations_par_uai.get(r["uai"], [])
    etablissements.append({
        "uai": r["uai"],
        "identite": bloc_identite(r),
        "couverture": {
            "referentiel": bool(r["present_referentiel"]),
            "parcoursup": bool(r["present_parcoursup"]),
            "insersup": bool(r["present_insersup"]),
            "sise": bool(r["present_sise"]),
            "loyers": bool(r["present_loyers"]),
            "coordonnees": r["latitude"] == r["latitude"],  # False si NaN
        },
        "selectivite": bloc_selectivite(r),
        "insertion": bloc_insertion(r, types_is),
        "diplomes": bloc_diplomes(r, niveaux_si),
        "marche_locatif": bloc_loyers(r),
        "indicateurs_calcules": bloc_calcules(r),
        "formations": liste,
    })

dataset = {"metadonnees": METADONNEES, "etablissements": etablissements}
dataset["metadonnees"]["statistiques"] = {
    "nb_etablissements": len(etablissements),
    "nb_formations": int(sum(len(e["formations"]) for e in etablissements)),
    "nb_formations_appariees_discipline": int(
        sum(1 for e in etablissements for f in e["formations"] if f["niveau_appariement"] == "discipline")),
    "perimetre": "referentiel + InserSup + SISE" + (" + Parcoursup seul" if INCLURE_PARCOURSUP_SEUL else ""),
}

with open(dossier_sortie / "dataset_enseignement_superieur_2022.json", "w", encoding="utf-8") as fichier:
    json.dump(dataset, fichier, ensure_ascii=False, indent=1)
taille = (dossier_sortie / "dataset_enseignement_superieur_2022.json").stat().st_size / 1e6
log(f"  dataset_enseignement_superieur_2022.json : {len(etablissements)} etablissements, "
    f"{dataset['metadonnees']['statistiques']['nb_formations']} formations, {taille:.1f} Mo")

# ---------------------------------------------------------------------------
# 8. GeoJSON leger pour la carte
# ---------------------------------------------------------------------------
features = []
for e in etablissements:
    i = e["identite"]
    if i["latitude"] is None or i["longitude"] is None:
        continue
    s, d, m, c = (e["selectivite"] or {}), (e["diplomes"] or {}), \
        (e["marche_locatif"] or {}), (e["indicateurs_calcules"] or {})
    features.append({
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [i["longitude"], i["latitude"]]},
        "properties": {
            "uai": e["uai"], "nom": i["nom"], "type_etablissement": i["type_etablissement"],
            "statut": i["statut"], "commune": i["commune"], "region": i["region"],
            "site_web": i["site_web"],
            "code_commune": i["code_commune"],
            "origine_code_commune": i["provenance"]["origine_code_commune"],
            "nb_formations": s.get("nb_formations"),
            "pression_globale": s.get("pression_globale"),
            "taux_acces_pondere_pct": s.get("taux_acces_pondere_pct"),
            "nb_diplomes": d.get("nb_diplomes"),
            "loyer_1_2_pieces_eur_m2": m.get("loyer_1_2_pieces_eur_m2"),
            "loyer_3_pieces_plus_eur_m2": m.get("loyer_3_pieces_plus_eur_m2"),
            "loyer_studio_30m2_estime_eur": c.get("loyer_studio_30m2_estime_eur"),
            "couverture": e["couverture"],
            "formations": [
                {
                    "code_formation": f["code_formation"],
                    "filiere": f["filiere"],
                    "type_formation": f["type_formation"],
                    "specialite": f["specialite"],
                    "code_secteur_disciplinaire": f["discipline"]["code"],
                    "capacite": f["parcoursup"]["capacite"],
                    "nb_candidats": f["parcoursup"]["nb_candidats"],
                    "taux_acces_pct": f["parcoursup"]["taux_acces_pct"],
                    "taux_emploi_12m_pondere": (f["insertion_discipline"] or {}).get("taux_emploi_12m_pondere"),
                    "taux_emploi_stable_12m_pondere": (f["insertion_discipline"] or {}).get("taux_emploi_stable_12m_pondere"),
                    "salaire_median_12m_pondere": (f["insertion_discipline"] or {}).get("salaire_median_12m_pondere"),
                    "nb_diplomes_discipline": (f["diplomes_discipline"] or {}).get("nb_diplomes"),
                    "part_loyer_salaire_discipline_pct": (f["ratio_loyer_salaire_discipline"] or {}).get(
                        "part_loyer_salaire_discipline_pct"
                    ),
                }
                for f in e["formations"]
            ],
        },
    })
with open(dossier_sortie / "etablissements_2022.geojson", "w", encoding="utf-8") as fichier:
    json.dump({"type": "FeatureCollection", "features": features}, fichier, ensure_ascii=False)
log(f"  etablissements_2022.geojson : {len(features)} points")

# ---------------------------------------------------------------------------
# 9. Schema JSON
# ---------------------------------------------------------------------------


def T(type_, desc, nullable=True, **kw):
    t = [type_, "null"] if nullable else type_
    return {"type": t, "description": desc, **kw}


def S(desc, nullable=True, **kw):
    return T("string", desc, nullable, **kw)


def N(desc, mini=None, maxi=None, nullable=True):
    kw = {}
    if mini is not None:
        kw["minimum"] = mini
    if maxi is not None:
        kw["maximum"] = maxi
    return T("number", desc, nullable, **kw)


def I(desc, mini=0, nullable=True):
    return T("integer", desc, nullable, minimum=mini)


def O(proprietes, desc="", nullable=False):
    return {
        "type": ["object", "null"] if nullable else "object",
        "description": desc,
        "properties": proprietes,
        "required": list(proprietes),
        "additionalProperties": False,
    }


PROV = O({
    "source": S("Identifiant de la source (voir metadonnees.sources) ou combinaison de sources", False),
    "annee": I("Annee de reference", 2000, False),
    "methode": S("Cle de metadonnees.methodes decrivant le calcul ou la jointure", False),
}, "Provenance de l'information")

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Etablissements de l'enseignement superieur : selectivite, insertion, loyers (2022)",
    "description": "Schema du jeu de donnees produit par 02_jointures_json.py. Les blocs null signifient "
                   "que la source ne contient pas l'etablissement (voir etablissements[].couverture).",
    "type": "object",
    "required": ["metadonnees", "etablissements"],
    "additionalProperties": False,
    "properties": {
        "metadonnees": {
            "type": "object",
            "description": "Description du jeu de donnees, de ses sources, methodes et limites",
            "required": ["titre", "description", "version", "date_generation", "annee_reference", "langue",
                         "auteurs", "licence_dataset", "sources", "geographie_inference", "methodes", "limites_connues", "statistiques"],
            "additionalProperties": False,
            "properties": {
                "titre": {"type": "string"}, "description": {"type": "string"},
                "version": {"type": "string"}, "date_generation": {"type": "string", "format": "date"},
                "annee_reference": {"type": "integer"}, "langue": {"type": "string"},
                "auteurs": {"type": "array", "items": {"type": "string"}},
                "licence_dataset": {"type": "string"},
                "sources": {"type": "array", "items": {
                    "type": "object",
                    "required": ["id", "nom", "url", "licence", "fichier_harmonise"],
                    "additionalProperties": False,
                    "properties": {k: {"type": "string"} for k in
                                   ["id", "nom", "url", "licence", "fichier_harmonise"]}}},
                "geographie_inference": O({
                    "millesime": I("Millesime geographique", 2000, False),
                    "fichier_preuves": S("Table des codes inferes et des points controles", False),
                    "sha256_preuves": S("Empreinte SHA-256 de la table des preuves", False),
                    **{
                        source: O({
                            "producteur": S("Producteur", False),
                            "url": S("Page de description", False),
                            "ressource": S("Fichier jouant le role de reference", False),
                            "licence": S("Licence de la source", False),
                            "sha256": S("Empreinte SHA-256 de la ressource", False),
                        })
                        for source in ("cog", "contours")
                    },
                }),
                "methodes": {"type": "object", "additionalProperties": {"type": "string"}},
                "limites_connues": {"type": "array", "items": {"type": "string"}},
                "statistiques": {"type": "object", "additionalProperties": True},
            },
        },
        "etablissements": {"type": "array", "items": {
            "type": "object",
            "required": ["uai", "identite", "couverture", "selectivite", "insertion", "diplomes",
                         "marche_locatif", "indicateurs_calcules", "formations"],
            "additionalProperties": False,
            "properties": {
                "uai": {"type": "string", "pattern": "^(?:[0-9]{7}|T[0-9]{6})[A-Z]$",
                        "description": "Code UAI principal de l'etablissement (identifiant unique)"},
                "identite": O({
                    "nom": S("Nom de l'etablissement"),
                    "nom_court": S("Nom court"), "sigle": S("Sigle"),
                    "type_etablissement": S("Type (Universite, Ecole...)"),
                    "statut": S("public / prive (referentiel)"),
                    "statut_juridique": S("Statut juridique"),
                    "site_web": S("Site web"), "id_paysage": S("Identifiant Paysage"),
                    "anciens_uai": S("Anciens codes UAI"), "uai_secondaire": S("Second code UAI"),
                    "adresse": S("Adresse"), "code_postal": S("Code postal"),
                    "commune": S("Commune"), "code_commune": S("Code commune INSEE (5 caracteres)"),
                    "code_departement": S("Code departement"), "departement": S("Departement"),
                    "code_region": S("Code region"), "region": S("Region"),
                    "latitude": N("Latitude WGS84", -90, 90), "longitude": N("Longitude WGS84", -180, 180),
                    "inscrits": O({
                        "2022_23": I("Inscrits 2022-23"), "2023_24": I("Inscrits 2023-24"),
                        "2024_25": I("Inscrits 2024-25"),
                    }, "Effectifs inscrits (referentiel)"),
                    "provenance": O({
                        "source": S("referentiel ou complement", False),
                        "methode": S("Methode", False),
                        "origine_nom": S("Source du nom"), "origine_commune": S("Source de la commune"),
                        "origine_code_commune": {
                            "enum": ["referentiel", "sise", "inference_cog_2022", None],
                            "description": "Code fourni par le referentiel ou SISE, ou code infere et verifie",
                        },
                        "origine_coordonnees": S("Source des coordonnees"),
                    }, "Provenance de l'identite"),
                }, "Identite et localisation"),
                "couverture": O({
                    "referentiel": {"type": "boolean"}, "parcoursup": {"type": "boolean"},
                    "insersup": {"type": "boolean"}, "sise": {"type": "boolean"},
                    "loyers": {"type": "boolean"}, "coordonnees": {"type": "boolean"},
                }, "Sources dans lesquelles l'etablissement a ete retrouve"),
                "selectivite": O({
                    "nb_formations": I("Nombre de formations Parcoursup"),
                    "nb_formations_selectives": I("dont formations selectives"),
                    "part_formations_selectives_pct": N("Part de formations selectives (%)", 0, 100),
                    "capacite_totale": I("Somme des capacites"),
                    "nb_candidats_total": I("Somme des candidats"),
                    "nb_propositions_total": I("Somme des propositions d'admission"),
                    "pression_globale": N("Candidats / capacite", 0),
                    "taux_acces_pondere_pct": N("Taux d'acces Parcoursup, moyenne ponderee par les candidats (%)", 0, 100),
                    "statut_parcoursup": S("Statut de l'etablissement dans Parcoursup"),
                    "formations_par_type": {"type": "object", "additionalProperties": {"type": "integer"},
                                            "description": "Nombre de formations par type (Licence, BUT...)"},
                    "provenance": PROV,
                }, "Selectivite (Parcoursup)", nullable=True),
                "insertion": O({
                    "nb_lignes_source": I("Lignes InserSup agregees"),
                    "nb_diplomes_distincts": I("Diplomes SISE distincts references"),
                    "nb_sortants_6m": I("Sortants a 6 mois"), "nb_sortants_12m": I("Sortants a 12 mois"),
                    "nb_sortants_12m_avec_taux": I("Sortants couverts par un taux d'emploi a 12 mois"),
                    "nb_sortants_12m_avec_salaire": I("Sortants couverts par un salaire a 12 mois"),
                    "par_type_diplome": {"type": "array", "description": "Detail par type de diplome",
                                         "items": O({
                                             "type_diplome": S("Type de diplome", False),
                                             "nb_sortants_12m": I("Sortants a 12 mois"),
                                             "taux_emploi_12m_pondere": N("Taux d'emploi a 12 mois (%)", 0, 100),
                                             "salaire_median_12m_pondere": N("Salaire (moyenne ponderee des medianes)", 0),
                                         })},
                    "provenance": PROV,
                }, "Insertion professionnelle (InserSup)", nullable=True),
                "diplomes": O({
                    "nb_lignes_source": I("Lignes SISE agregees"),
                    "nb_diplomes": I("Diplomes delivres"),
                    "nb_diplomes_femmes": I("dont femmes"),
                    "part_femmes_pct": N("Part de femmes (%)", 0, 100),
                    "nb_diplomes_internationaux": I("dont etudiants internationaux"),
                    "part_internationaux_pct": N("Part d'internationaux (%)", 0, 100),
                    "par_niveau": {"type": "object", "additionalProperties": {"type": ["integer", "null"]},
                                   "description": "Diplomes par regroupement (Licence, Master, Doctorat...)"},
                    "provenance": PROV,
                }, "Diplomes delivres (SISE)", nullable=True),
                "marche_locatif": O({
                    "code_commune": S("Code commune INSEE", False),
                    "nom_commune": S("Nom de la commune"),
                    "loyer_1_2_pieces_eur_m2": N("Loyer d'annonce, 1 a 2 pieces (EUR/m2)", 0),
                    "loyer_3_pieces_plus_eur_m2": N("Loyer d'annonce, 3 pieces et plus (EUR/m2)", 0),
                    "provenance": PROV,
                }, "Loyers d'annonce de la commune (Carte des loyers)", nullable=True),
                "indicateurs_calcules": O({
                    "loyer_studio_30m2_estime_eur": N("Loyer estime d'un studio de 30 m2 (EUR)", 0),
                    "hypotheses": S("Hypotheses du calcul", False),
                    "provenance": PROV,
                }, "Estimation du loyer d'un studio", nullable=True),
                "formations": {"type": "array", "description": "Formations Parcoursup de l'etablissement",
                               "items": O({
                                   "code_formation": S("Code de formation Parcoursup", False),
                                   "filiere": S("Filiere", False),
                                   "type_formation": S("Type de formation (debut de la filiere)"),
                                   "specialite": S("Specialite de la formation"),
                                   "selectivite": S("formation selective / non selective"),
                                   "commune": S("Commune du site de la formation"),
                                   "latitude": N("Latitude du site", -90, 90),
                                   "longitude": N("Longitude du site", -180, 180),
                                   "parcoursup": O({
                                       "capacite": I("Capacite d'accueil"),
                                       "nb_candidats": I("Candidats"),
                                       "nb_propositions": I("Propositions d'admission"),
                                       "taux_acces_pct": N("Taux d'acces (%)", 0, 100),
                                       "pression": N("Candidats / capacite", 0),
                                       "provenance": PROV,
                                   }),
                                   "discipline": O({
                                       "code": S("Code du secteur disciplinaire InserSup/SISE"),
                                       "libelle": S("Libelle du secteur"),
                                       "statut_association": S("associe / double_discipline / non_associe", False),
                                       "disciplines_possibles": {"type": "array", "items": {"type": "string"}},
                                       "provenance": PROV,
                                   }),
                                   "niveau_appariement": {"type": "string", "enum": ["discipline", "etablissement"],
                                                          "description": "discipline : indicateurs InserSup/SISE "
                                                          "propres a la discipline ; etablissement : aucune "
                                                          "jointure disciplinaire disponible"},
                                   "insertion_discipline": O({
                                       "nb_sortants_12m": I("Sortants a 12 mois"),
                                       "taux_emploi_12m_pondere": N("Taux d'emploi a 12 mois (%)", 0, 100),
                                       "taux_emploi_stable_12m_pondere": N("Taux d'emploi stable a 12 mois (%)", 0, 100),
                                       "salaire_median_12m_pondere": N("Salaire (moyenne ponderee des medianes)", 0),
                                       "nb_lignes_source": I("Lignes InserSup agregees"),
                                       "provenance": PROV,
                                   }, nullable=True),
                                   "ratio_loyer_salaire_discipline": O({
                                       "part_loyer_salaire_discipline_pct": N("Part estimee du loyer dans le salaire (%)", 0, nullable=False),
                                       "provenance": PROV,
                                   }, "Ratio indicatif pour la commune de reference et le secteur disciplinaire", nullable=True),
                                   "diplomes_discipline": O({
                                       "nb_diplomes": I("Diplomes delivres"),
                                       "part_femmes_pct": N("Part de femmes (%)", 0, 100),
                                       "nb_lignes_source": I("Lignes SISE agregees"),
                                       "provenance": PROV,
                                   }, nullable=True),
                               })},
            },
        }},
    },
}
with open(dossier_sortie / "schema_dataset.json", "w", encoding="utf-8") as fichier:
    json.dump(SCHEMA, fichier, ensure_ascii=False, indent=1)
log("  schema_dataset.json ecrit")

with open(dossier_sortie / "rapport_jointures.txt", "w", encoding="utf-8") as fichier:
    fichier.write("\n".join(lignes_rapport) + "\n")
log("  rapport_jointures.txt ecrit")
log("\nTERMINE : fichiers finaux dans output/.")
