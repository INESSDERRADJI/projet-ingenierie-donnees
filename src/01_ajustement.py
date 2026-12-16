"""
01_ajustement.py : etape 1 du pipeline.
Prepare chaque source au niveau etablissement (une ligne par UAI principal) avant les jointures.
"""

import json
from pathlib import Path

import pandas as pd

racine_projet = Path(__file__).resolve().parents[1]
dossier_harmonise = racine_projet / "data" / "harmonized"
dossier_intermediaire = racine_projet / "data" / "intermediate"


# Fonctions utiles

def lire(chemin):
    return pd.read_csv(chemin, sep=";", encoding="utf-8-sig", dtype=str)


def ecrire(df, nom, cle=None):
    """Ecrit le CSV (et verifie que la cle est unique)."""
    if cle is not None:
        doublons = df.duplicated(cle).sum()
        assert doublons == 0, f"{nom} : {doublons} doublons sur {cle}"
    df.to_csv(dossier_intermediaire / nom, sep=";", index=False, encoding="utf-8-sig")
    print(f"  {nom} : {len(df)} lignes, {len(df.columns)} colonnes")


def en_nombres(df, colonnes):
    for c in colonnes:
        df[c] = pd.to_numeric(df[c], errors="coerce")


def mode(serie):
    """Valeur la plus frequente."""
    s = serie.dropna()
    s = s[s.astype(str).str.strip() != ""]
    return s.mode().iloc[0] if len(s) else pd.NA


def moyenne_ponderee(df, cles, valeur, poids, nom):
    """Moyenne ponderee par groupe (on ignore les lignes sans valeur ou sans poids)."""
    d = df.dropna(subset=[valeur, poids])
    d = d[d[poids] > 0]
    groupes = [d[c] for c in cles]
    moyenne = (d[valeur] * d[poids]).groupby(groupes).sum() / d[poids].groupby(groupes).sum()
    return moyenne.rename(nom)


def somme(v):
    return v.sum(min_count=1)  # NaN si tout est vide


# 1. Lecture et UAI principal
print("\n1. LECTURE ET UAI PRINCIPAL")

parcoursup = lire(dossier_harmonise / "parcoursup_2022_harmonise.csv")
insersup = lire(dossier_harmonise / "insersup_2022_harmonise.csv")
sise = lire(dossier_harmonise / "sise_2022_harmonise.csv")
loyers_h = lire(dossier_harmonise / "loyers_2022_harmonise.csv")
loyers_prep = lire(dossier_intermediaire / "loyers_2022_prepares.csv")
corr_uai = lire(dossier_intermediaire / "correspondance_uai.csv")
corr_disc = lire(dossier_intermediaire / "correspondance_disciplines.csv")

assert not corr_uai["code_uai"].duplicated().any(), "correspondance_uai : UAI en double"
# tous les UAI -> UAI principal
vers_principal = dict(zip(corr_uai["code_uai"], corr_uai["code_uai_principal"]))

# applique l'UAI principal aux trois sources
for nom, df in [("Parcoursup", parcoursup), ("InserSup", insersup), ("SISE", sise)]:
    df["uai_principal"] = df["code_uai"].map(vers_principal).fillna(df["code_uai"])
    remplaces = (df["uai_principal"] != df["code_uai"]).sum()
    inconnus = (~df["code_uai"].isin(corr_uai["code_uai"])).sum()
    print(f"  {nom} : {remplaces} lignes ramenees a l'UAI principal, "
          f"{inconnus} lignes dont l'UAI est absent du referentiel (conservees telles quelles)")


# 2. Parcoursup
print("\n2. PARCOURSUP")

en_nombres(parcoursup, ["capacite", "nb_candidats", "nb_propositions", "taux_acces", "pression"])

# separe la latitude et la longitude
coords = parcoursup["coordonnees_gps"].str.split(",", expand=True)
parcoursup["lat"] = pd.to_numeric(coords[0], errors="coerce")
parcoursup["lon"] = pd.to_numeric(coords[1], errors="coerce")

# type de formation = debut de la filiere (Licence, BUT, BTS...)
parcoursup["type_formation"] = parcoursup["filiere"].str.split(" - ").str[0].str.strip()

# ajoute la discipline (table de correspondance)
corr_disc = corr_disc.rename(columns={"statut": "statut_discipline"})
formations = parcoursup.merge(
    corr_disc, on=["filiere", "specialite_formation"], how="left", validate="many_to_one"
)
assert len(formations) == len(parcoursup), "La jointure des disciplines a duplique des lignes"
assert formations["statut_discipline"].notna().all(), "Formations sans ligne de correspondance"
print("  Statuts de discipline :", formations["statut_discipline"].value_counts().to_dict())
print("  code_formation en double :", formations["code_formation"].duplicated().sum())

# colonnes gardees pour le fichier des formations
colonnes_formations = [
    "uai_principal", "code_uai", "code_formation", "filiere", "type_formation",
    "specialite_formation", "selectivite", "statut_etablissement", "commune",
    "code_departement", "departement", "region", "lat", "lon",
    "capacite", "nb_candidats", "nb_propositions", "taux_acces", "pression",
    "code_secteur_disciplinaire", "disciplines_possibles", "statut_discipline",
]
ecrire(formations[colonnes_formations], "formations_parcoursup.csv")

# regroupe par etablissement
cle = ["uai_principal"]
g = formations.groupby(cle)
etab_ps = g.agg(
    nom=("etablissement", mode),
    commune=("commune", mode),
    code_departement=("code_departement", mode),
    departement=("departement", mode),
    region=("region", mode),
    statut_parcoursup=("statut_etablissement", mode),
    nb_formations=("code_formation", "size"),
    nb_formations_selectives=("selectivite", lambda v: (v == "formation sélective").sum()),
    capacite_totale=("capacite", somme),
    nb_candidats_total=("nb_candidats", somme),
    nb_propositions_total=("nb_propositions", somme),
).reset_index()

etab_ps["part_formations_selectives_pct"] = (
    100 * etab_ps["nb_formations_selectives"] / etab_ps["nb_formations"]
)
etab_ps["pression_globale"] = (
    etab_ps["nb_candidats_total"] / etab_ps["capacite_totale"].where(etab_ps["capacite_totale"] > 0)
)
taux = moyenne_ponderee(formations, cle, "taux_acces", "nb_candidats", "taux_acces_pondere_pct")
etab_ps = etab_ps.merge(taux.reset_index(), on="uai_principal", how="left")

# coordonnees : site le plus frequent des formations
site = (
    formations.dropna(subset=["lat", "lon"])
    .groupby(["uai_principal", "lat", "lon"]).size().rename("n").reset_index()
    .sort_values(["uai_principal", "n", "lat", "lon"], ascending=[True, False, True, True])
    .drop_duplicates("uai_principal")[["uai_principal", "lat", "lon"]]
)
etab_ps = etab_ps.merge(site, on="uai_principal", how="left")

# nombre de formations par type (stocke en JSON)
repartition = {}
comptes = formations.groupby(["uai_principal", "type_formation"]).size()
for (uai, type_f), n in comptes.items():
    repartition.setdefault(uai, {})[type_f] = int(n)
etab_ps["types_formation"] = etab_ps["uai_principal"].map(
    lambda u: json.dumps(repartition[u], ensure_ascii=False, sort_keys=True)
)
ecrire(etab_ps, "etab_parcoursup.csv", cle=cle)


# 3. InserSup
print("\n3. INSERSUP")

# convertit les indicateurs en nombres
en_nombres(insersup, [
    "taux_emploi_6m", "taux_emploi_stable_6m", "nb_sortants_6m",
    "taux_emploi_12m", "taux_emploi_stable_12m", "salaire_median_12m", "nb_sortants_12m",
])
insersup = insersup.dropna(subset=["uai_principal"]).copy()


# Le taux stable porte sur les salaries. Ne pas reconstruire de taux masque.
for mois in ("6m", "12m"):
    sortants = insersup[f"nb_sortants_{mois}"]
    emploi = insersup[f"taux_emploi_{mois}"]
    stable = insersup[f"taux_emploi_stable_{mois}"]
    salaries = (sortants * emploi / 100).round()
    # Avec deux decimales, un effectif < 10 000 rend l'entier compatible unique.
    valide = sortants.between(1, 9999) & (100 * salaries / sortants - emploi).abs().le(0.005001)
    if (stable.notna() & ~valide).any():
        raise ValueError(f"Denominateur de l'emploi stable ambigu a {mois}")
    insersup[f"salaries_{mois}"] = salaries.where(valide)


def agreger_insersup(df, cles, *, avec_taux_6m=True):
    res = df.groupby(cles).agg(
        nb_lignes_insersup=("code_uai", "size"),
        nb_diplomes_distincts=("code_diplome_sise", "nunique"),
        nb_sortants_6m=("nb_sortants_6m", somme),
        nb_sortants_12m=("nb_sortants_12m", somme),
    )
    if avec_taux_6m:
        for nom, valeur, poids in [
            ("taux_emploi_6m_pondere", "taux_emploi_6m", "nb_sortants_6m"),
            ("taux_emploi_stable_6m_pondere", "taux_emploi_stable_6m", "salaries_6m"),
        ]:
            res = res.join(moyenne_ponderee(df, cles, valeur, poids, nom))
    for nom, valeur, poids in [
        ("taux_emploi_12m_pondere", "taux_emploi_12m", "nb_sortants_12m"),
        ("taux_emploi_stable_12m_pondere", "taux_emploi_stable_12m", "salaries_12m"),
        ("salaire_median_12m_pondere", "salaire_median_12m", "nb_sortants_12m"),
    ]:
        res = res.join(moyenne_ponderee(df, cles, valeur, poids, nom))
    # sortants couverts par un taux ou un salaire
    for nom, valeur in [
        ("nb_sortants_12m_avec_taux", "taux_emploi_12m"),
        ("nb_sortants_12m_avec_salaire", "salaire_median_12m"),
    ]:
        d = df.dropna(subset=[valeur])
        res = res.join(d.groupby(cles)["nb_sortants_12m"].sum().rename(nom))
        res[nom] = res[nom].fillna(0)
    return res.reset_index()


# identite, effectifs et indicateurs a 12 mois par etablissement
etab_is = agreger_insersup(insersup, ["uai_principal"], avec_taux_6m=False)
identite_is = insersup.groupby("uai_principal").agg(
    nom=("etablissement", mode), region=("region", mode), code_region=("code_region", mode)
).reset_index()
etab_is = identite_is.merge(etab_is, on="uai_principal", how="left", validate="one_to_one")
ecrire(etab_is, "etab_insersup.csv", cle=["uai_principal"])

# par type de diplome
par_type = agreger_insersup(
    insersup.dropna(subset=["type_diplome"]), ["uai_principal", "type_diplome"]
)
ecrire(par_type, "etab_insersup_par_type.csv", cle=["uai_principal", "type_diplome"])

# par secteur disciplinaire
i_secteur = insersup.dropna(subset=["code_secteur_disciplinaire"])
i_secteur = i_secteur[i_secteur["code_secteur_disciplinaire"].str.strip() != ""]
ecrire(
    agreger_insersup(i_secteur, ["uai_principal", "code_secteur_disciplinaire"]),
    "insersup_uai_secteur.csv", cle=["uai_principal", "code_secteur_disciplinaire"],
)
print("  Ponderation par les sortants, ou par les salaries pour la part stable.")


# 4. SISE
print("\n4. SISE")

en_nombres(sise, ["nb_diplomes", "nb_diplomes_femmes", "nb_diplomes_internationaux"])
sise = sise.dropna(subset=["uai_principal"]).copy()

# pas de doublons, sinon double comptage
cle_fine = [
    "uai_principal", "nature_diplome", "regroupement_diplome", "diplome_delivre",
    "cycle_lmd", "specialite_dut", "secteur_disciplinaire",
]
doublons = sise.duplicated(cle_fine).sum()
assert doublons == 0, f"SISE : {doublons} lignes en double au niveau le plus fin"
print(f"  Controle : 0 doublon au niveau le plus fin ({len(sise)} lignes), "
      f"{sise['diplome_delivre'].nunique()} categories de diplomes distinctes.")
suspectes = sise[sise["diplome_delivre"].str.contains("total", case=False, na=False)]
print(f"  Lignes 'total' suspectes : {len(suspectes)}")


# somme des diplomes par groupe
def agreger_sise(df, cles):
    res = df.groupby(cles).agg(
        nb_lignes_sise=("code_uai", "size"),
        nb_diplomes=("nb_diplomes", somme),
    )
    # parts calculees seulement sur les lignes avec un effectif
    for nom, col in [("femmes", "nb_diplomes_femmes"), ("internationaux", "nb_diplomes_internationaux")]:
        ok = df.dropna(subset=[col, "nb_diplomes"])
        num = ok.groupby(cles)[col].sum()
        den = ok.groupby(cles)["nb_diplomes"].sum()
        res = res.join(num.rename(f"nb_diplomes_{nom}"))
        res = res.join((100 * num / den).rename(f"part_{nom}_pct"))
    return res.reset_index()


identite_si = sise.groupby("uai_principal").agg(
    nom=("etablissement", mode),
    type_etablissement=("type_etablissement", mode),
    region=("region", mode),
    code_region=("code_region", mode),
    commune=("commune", mode),
    code_commune=("code_commune", mode),
    departement=("departement", mode),
).reset_index()
etab_si = identite_si.merge(
    agreger_sise(sise, ["uai_principal"]), on="uai_principal", how="left", validate="one_to_one"
)
ecrire(etab_si, "etab_sise.csv", cle=["uai_principal"])

par_niveau = sise.groupby(["uai_principal", "regroupement_diplome"], as_index=False).agg(
    nb_diplomes=("nb_diplomes", somme)
)
ecrire(par_niveau, "etab_sise_par_niveau.csv", cle=["uai_principal", "regroupement_diplome"])

s_secteur = sise.dropna(subset=["code_secteur_disciplinaire"])
s_secteur = s_secteur[s_secteur["code_secteur_disciplinaire"].str.strip() != ""]
ecrire(
    agreger_sise(s_secteur, ["uai_principal", "code_secteur_disciplinaire"]),
    "sise_uai_secteur.csv", cle=["uai_principal", "code_secteur_disciplinaire"],
)


# 5. Loyers et libelles de disciplines
print("\n5. LOYERS ET LIBELLES")

# nom de chaque commune
noms_communes = loyers_h[["code_commune", "nom_commune"]].drop_duplicates("code_commune")
loyers_communes = loyers_prep.merge(noms_communes, on="code_commune", how="left", validate="one_to_one")
assert len(loyers_communes) == len(loyers_prep)
ecrire(loyers_communes, "loyers_communes.csv", cle=["code_commune"])

# libelles des disciplines (code -> nom)
libelles = pd.concat([
    sise[["code_secteur_disciplinaire", "secteur_disciplinaire"]],
    insersup[["code_secteur_disciplinaire", "secteur_disciplinaire"]],
]).dropna()
libelles = (
    libelles.groupby("code_secteur_disciplinaire")["secteur_disciplinaire"].agg(mode)
    .rename("libelle").reset_index()
)
ecrire(libelles, "libelles_disciplines.csv", cle=["code_secteur_disciplinaire"])

print("\nTERMINE : 10 CSV prepares dans data/intermediate/.")
