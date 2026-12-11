from pathlib import Path

import pandas as pd

racine_projet = Path(__file__).resolve().parents[2]
fichier_brut = racine_projet / "data" / "raw" / "fr-esr-insersup.csv"
fichier_sortie = racine_projet / "data" / "cleaned" / "insersup_nettoye_v2.csv"

# 1. Lire le fichier original
df = pd.read_csv(fichier_brut,sep=None,engine="python",encoding="utf-8-sig",dtype={"Promotion": str})

# 2. Garder uniquement les diplômés et les catégories "ensemble"
df = df[df["Genre"] == "ensemble"]
df = df[df["Nationalité"] == "ensemble"]
df = df[df["Régime d'inscription"] == "ensemble"]
df = df[df["Obtention du diplôme"] == "diplômé"]

# 3. Garder les colonnes utiles
colonnes_utiles = [
    "Établissement",
    "Code UAI de l'établissement",
    "Type de diplôme",
    "Libellé du diplôme",
    "Domaine disciplinaire",
    "Discipline",
    "Code du diplôme SISE",
    "Région",
    "Code de la région",
    "Promotion",
    "6-Taux d'emploi salarié en France - 6 mois après le diplôme",
    "6-Taux de sortants en emploi stable - 6 mois après le diplôme",
    "6-Nombre de sortants - 6 mois après le diplôme",
    "12-Taux d'emploi salarié en France - 12 mois après le diplôme",
    "12-Taux de sortants en emploi stable - 12 mois après le diplôme",
    "12-Salaire mensuel net médian en équivalent temps plein - 12 mois après le diplôme",
    "12-Nombre de sortants - 12 mois après le diplôme",
    "Secteur disciplinaire",
    "Code du secteur disciplinaire"
]

df = df[colonnes_utiles].copy()

# 4. Convertir les indicateurs en nombres
colonnes_numeriques = [
    "6-Taux d'emploi salarié en France - 6 mois après le diplôme",
    "6-Taux de sortants en emploi stable - 6 mois après le diplôme",
    "6-Nombre de sortants - 6 mois après le diplôme",
    "12-Taux d'emploi salarié en France - 12 mois après le diplôme",
    "12-Taux de sortants en emploi stable - 12 mois après le diplôme",
    "12-Salaire mensuel net médian en équivalent temps plein - 12 mois après le diplôme",
    "12-Nombre de sortants - 12 mois après le diplôme"
]

for colonne in colonnes_numeriques:
    df[colonne] = pd.to_numeric(df[colonne], errors="coerce")

# 5. Garder les promotions individuelles de 2019 à 2024
annees = ["2019", "2020", "2021", "2022", "2023", "2024"]

df = df[df["Promotion"].str.strip().isin(annees)].copy()

# 6. Supprimer les lignes agrégées ("all") et les codes manquants
colonnes_codes = [
    "Code UAI de l'établissement",
    "Code du diplôme SISE",
    "Code du secteur disciplinaire"
]

for colonne in colonnes_codes:
    df = df[df[colonne].notna()].copy()
    df = df[df[colonne].astype(str).str.strip().str.lower() != "all"].copy()

# 7. Remplacer les taux impossibles par NaN
colonnes_taux = [
    "6-Taux d'emploi salarié en France - 6 mois après le diplôme",
    "6-Taux de sortants en emploi stable - 6 mois après le diplôme",
    "12-Taux d'emploi salarié en France - 12 mois après le diplôme",
    "12-Taux de sortants en emploi stable - 12 mois après le diplôme"
]

for colonne in colonnes_taux:
    df.loc[df[colonne] < 0, colonne] = float("nan")
    df.loc[df[colonne] > 100, colonne] = float("nan")

# 8. Renommer les colonnes
df = df.rename(columns={
    "Établissement": "etablissement",
    "Code UAI de l'établissement": "code_uai",
    "Type de diplôme": "type_diplome",
    "Libellé du diplôme": "nom_diplome",
    "Domaine disciplinaire": "domaine_disciplinaire",
    "Discipline": "discipline",
    "Code du diplôme SISE": "code_diplome_sise",
    "Région": "region",
    "Code de la région": "code_region",
    "Promotion": "promotion",
    "6-Taux d'emploi salarié en France - 6 mois après le diplôme": "taux_emploi_6m",
    "6-Taux de sortants en emploi stable - 6 mois après le diplôme": "taux_emploi_stable_6m",
    "6-Nombre de sortants - 6 mois après le diplôme": "nb_sortants_6m",
    "12-Taux d'emploi salarié en France - 12 mois après le diplôme": "taux_emploi_12m",
    "12-Taux de sortants en emploi stable - 12 mois après le diplôme": "taux_emploi_stable_12m",
    "12-Salaire mensuel net médian en équivalent temps plein - 12 mois après le diplôme": "salaire_median_12m",
    "12-Nombre de sortants - 12 mois après le diplôme": "nb_sortants_12m",
    "Secteur disciplinaire": "secteur_disciplinaire",
    "Code du secteur disciplinaire": "code_secteur_disciplinaire"
})
# 9. Enregistrer dans un NOUVEAU fichier
df.to_csv(fichier_sortie,sep=";",index=False,encoding="utf-8-sig")

