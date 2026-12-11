
import pandas as pd
from pathlib import Path

# 1. CHARGEMENT DES 5 FICHIERS


racine_projet = Path(__file__).resolve().parents[1]
dossier_nettoye = racine_projet / "data" / "cleaned"
dossier_harmonise = racine_projet / "data" / "harmonized"

parcoursup = pd.read_csv(
    dossier_nettoye / "parcoursup_nettoye_2022_2025.csv",
    sep=";",
    encoding="utf-8-sig",
    dtype=str
)

referentiel = pd.read_excel(
    dossier_nettoye / "referentiel_etablissement_nettoye (2).xlsx",
    dtype=str
)

loyers = pd.read_csv(
    dossier_nettoye / "loyers_2022_propre.csv",
    sep=";",
    encoding="utf-8-sig",
    dtype=str
).rename(columns={"code_insee": "code_commune"})
loyers["loyer_m2"] = loyers["loyer_m2"].str.replace(",", ".", regex=False)

insersup = pd.read_csv(
    dossier_nettoye / "insersup_nettoye_v2.csv",
    sep=";",
    encoding="utf-8-sig",
    dtype=str
)

sise = pd.read_csv(
    dossier_nettoye / "sise_diplomes_nettoye copie.csv",
    sep=";",
    encoding="utf-8-sig",
    dtype=str
)



# 2. FONCTIONS D'HARMONISATION


# Codes UAI : texte, sans espaces, en majuscules
def harmoniser_uai(colonne):
    return colonne.astype("string").str.strip().str.upper()


# Codes départementaux : 75, 06, 2A, 971...
def harmoniser_departement(colonne):
    codes = (
        colonne.astype("string")
        .str.strip()
        .str.upper()
        .str.replace(r"\.0$", "", regex=True)
        .str.replace(r"^D", "", regex=True)
    )

    return codes.str.lstrip("0").str.zfill(2)


# Codes INSEE des communes : 06088, 75056...
def harmoniser_commune(colonne):
    return (
        colonne.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(5)
    )


# Codes disciplinaires : 03, 06, 39...
def harmoniser_secteur(colonne):
    codes = (
        colonne.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
    )

    # Compléter les codes numériques à un chiffre
    # sans modifier les codes manquants
    return codes.where(
        ~codes.str.fullmatch(r"\d+", na=False),
        codes.str.zfill(2)
    )



# 3. PARCOURSUP  que 2022 INESS


parcoursup["code_uai"] = harmoniser_uai(
    parcoursup["code_uai"]
)

parcoursup["code_formation"] = (
    parcoursup["code_formation"]
    .astype("string")
    .str.strip()
    .str.replace(r"\.0$", "", regex=True)
)

parcoursup["code_departement"] = harmoniser_departement(
    parcoursup["code_departement"]
)

# Convertir les indicateurs numériques
for colonne in [
    "annee",
    "capacite",
    "nb_candidats",
    "nb_propositions",
    "taux_acces"
]:
    parcoursup[colonne] = pd.to_numeric(
        parcoursup[colonne],
        errors="coerce"
    )

# Recalculer la pression pour éviter les valeurs manquantes
# lorsque la capacité est positive
parcoursup["pression"] = (
    parcoursup["nb_candidats"] /
    parcoursup["capacite"].where(parcoursup["capacite"] > 0)
)

# Garder uniquement 2022
parcoursup = parcoursup[
    parcoursup["annee"] == 2022
].copy()



# 4. REFERENTIEL DES ETABLISSEMENTS


# Renommer les colonnes
referentiel = referentiel.rename(columns={
    "code_uai2": "code_uai_2",
    "nom": "etablissement",
    "secteur": "statut_etablissement"
})

# Codes UAI
referentiel["code_uai"] = harmoniser_uai(
    referentiel["code_uai"]
)

referentiel["code_uai_2"] = harmoniser_uai(
    referentiel["code_uai_2"]
)

# Codes géographiques
referentiel["code_departement"] = harmoniser_departement(
    referentiel["code_departement"]
)

referentiel["code_commune"] = harmoniser_commune(
    referentiel["code_commune"]
)

# Codes postaux
referentiel["code_postal"] = (
    referentiel["code_postal"]
    .astype("string")
    .str.strip()
    .str.replace(r"\.0$", "", regex=True)
)

# Ne pas compléter le code postal de Rome
en_france = (
    referentiel["commune"]
    .astype("string")
    .str.strip()
    .str.casefold()
    .ne("rome")
    .fillna(False)
)

referentiel.loc[en_france, "code_postal"] = (
    referentiel.loc[en_france, "code_postal"].str.zfill(5)
)

# Coordonnées numériques
for colonne in ["latitude", "longitude"]:
    referentiel[colonne] = pd.to_numeric(
        referentiel[colonne],
        errors="coerce"
    )



# 5. LOYERS que 2022 ARRIS


loyers["code_commune"] = harmoniser_commune(
    loyers["code_commune"]
)

for colonne in ["annee", "loyer_m2"]:
    loyers[colonne] = pd.to_numeric(
        loyers[colonne],
        errors="coerce"
    )

loyers = loyers[
    loyers["annee"] == 2022
].copy()



# 6. INSERSUP - LYNDA


# Conserver uniquement la promotion 2022
insersup["promotion"] = pd.to_numeric(
    insersup["promotion"],
    errors="coerce"
)

insersup = insersup[
    insersup["promotion"] == 2022
].copy()

# Harmoniser les identifiants
insersup["code_uai"] = harmoniser_uai(
    insersup["code_uai"]
)

insersup["code_secteur_disciplinaire"] = harmoniser_secteur(
    insersup["code_secteur_disciplinaire"]
)

insersup["code_diplome_sise"] = (
    insersup["code_diplome_sise"]
    .astype("string")
    .str.strip()
)

# Conserver les indicateurs comme nombres
colonnes_numeriques_insersup = [
    "taux_emploi_6m",
    "taux_emploi_stable_6m",
    "nb_sortants_6m",
    "taux_emploi_12m",
    "taux_emploi_stable_12m",
    "salaire_median_12m",
    "nb_sortants_12m"
]

for colonne in colonnes_numeriques_insersup:
    insersup[colonne] = pd.to_numeric(
        insersup[colonne],
        errors="coerce"
    )


# 7. SISE - MEHDI


# Conserver uniquement l'année 2022
sise["annee"] = pd.to_numeric(
    sise["annee"],
    errors="coerce"
)

sise = sise[
    sise["annee"] == 2022
].copy()

# Harmoniser les identifiants
sise["code_uai"] = harmoniser_uai(
    sise["code_uai"]
)

sise["code_secteur_disciplinaire"] = harmoniser_secteur(
    sise["code_secteur_disciplinaire"]
)

sise["code_commune"] = harmoniser_commune(
    sise["code_commune"]
)

# Indicateurs numériques
colonnes_numeriques_sise = [
    "nb_diplomes",
    "nb_diplomes_femmes",
    "part_femmes",
    "nb_diplomes_internationaux",
    "part_internationaux"
]

for colonne in colonnes_numeriques_sise:
    sise[colonne] = pd.to_numeric(
        sise[colonne],
        errors="coerce"
    )


# 8. EXPORT DES 5 CSV HARMONISES


fichiers_sortie = {
    "parcoursup_2022_harmonise.csv": parcoursup,
    "referentiel_harmonise.csv": referentiel,
    "loyers_2022_harmonise.csv": loyers,
    "insersup_2022_harmonise.csv": insersup,
    "sise_2022_harmonise.csv": sise
}

for nom_fichier, df in fichiers_sortie.items():
    df.to_csv(
        dossier_harmonise / nom_fichier,
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )



# 9. VERIFICATIONS FINALES


for nom_fichier, df in fichiers_sortie.items():
    print(
        f"{nom_fichier} : "
        f"{len(df)} lignes, {len(df.columns)} colonnes"
    )

print("\nCODES DISCIPLINAIRES")
print(
    "InserSup :",
    insersup["code_secteur_disciplinaire"]
    .dropna().unique()[:10]
)

print(
    "SISE :",
    sise["code_secteur_disciplinaire"]
    .dropna().unique()[:10]
)

print("\nVERIFICATION PARCOURSUP")
print("Pressions manquantes :", parcoursup["pression"].isna().sum())

print("\nVERIFICATION NICE")
print(
    referentiel.loc[
        referentiel["commune"].str.strip().str.casefold() == "nice",
        ["code_commune", "code_postal", "code_departement"]
    ].to_string(index=False)
)

print("\nLes 5 fichiers CSV harmonisés ont été créés.")
