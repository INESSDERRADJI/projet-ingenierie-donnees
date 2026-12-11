
from pathlib import Path

import pandas as pd

racine_projet = Path(__file__).resolve().parents[2]
dossier_brut = racine_projet / "data" / "raw"
fichier_sortie = racine_projet / "data" / "cleaned" / "parcoursup_nettoye_2022_2025.csv"

# 1. Fichiers à traiter
fichiers = [
    "fr-esr-parcoursup_2022.csv",
    "fr-esr-parcoursup_2023.csv",
    "fr-esr-parcoursup_2024.csv",
    "fr-esr-parcoursup.csv"
]

# 2. Colonnes utiles : position et nouveau nom
colonnes = {
    0: "annee",
    1: "statut_etablissement",
    2: "code_uai",
    3: "etablissement",
    4: "code_departement",
    5: "departement",
    6: "region",
    8: "commune",
    9: "filiere",
    10: "selectivite",
    12: "filiere_detaillee",
    14: "specialite_formation",
    16: "coordonnees_gps",
    17: "capacite",
    18: "nb_candidats",
    45: "nb_propositions",
    109: "code_formation",
    112: "taux_acces"
}

donnees = []

# 3. Nettoyer chaque fichier
for fichier in fichiers:

    df = pd.read_csv(
        dossier_brut / fichier,
        sep=";",
        encoding="utf-8",
        encoding_errors="replace",
        low_memory=False
    )

    nombre_initial = len(df)

    # Garder les colonnes sélectionnées
    df = df.iloc[:, list(colonnes.keys())].copy()
    df.columns = list(colonnes.values())

    # Convertir les identifiants en texte
    for colonne in ["code_uai", "code_formation", "code_departement"]:
        df[colonne] = df[colonne].astype("string")

    # Convertir les indicateurs en nombres
    for colonne in ["capacite", "nb_candidats",
                    "nb_propositions", "taux_acces"]:
        df[colonne] = pd.to_numeric(df[colonne], errors="coerce")

    # Remplacer les valeurs négatives par NaN
    for colonne in ["capacite", "nb_candidats", "nb_propositions"]:
        df.loc[df[colonne] < 0, colonne] = float("nan")

    # Vérifier les taux d'accès
    df.loc[
        (df["taux_acces"] < 0) | (df["taux_acces"] > 100),
        "taux_acces"
    ] = float("nan")

    # Supprimer les doublons exacts
    df = df.drop_duplicates()

    # 4. Calculer la pression
    df["pression"] = (
        df["nb_candidats"] /
        df["capacite"].where(df["capacite"] > 0)
    )

    donnees.append(df)

    print(
        fichier,
        ":",
        nombre_initial,
        "lignes initiales,",
        len(df),
        "lignes conservées"
    )

# 5. Réunir les quatre années
resultat = pd.concat(donnees, ignore_index=True)

# 6. Exporter le résultat
resultat.to_csv(
    fichier_sortie,
    sep=";",
    index=False,
    encoding="utf-8-sig"
)

print("\nNETTOYAGE TERMINÉ")
print("Dimensions finales :", resultat.shape)
print("Valeurs manquantes :")
print(resultat.isna().sum().to_string())
