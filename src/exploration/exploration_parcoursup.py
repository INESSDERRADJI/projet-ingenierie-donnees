
from pathlib import Path

import pandas as pd

racine_projet = Path(__file__).resolve().parents[2]
dossier_donnees_brutes = racine_projet / "data" / "raw"

# 1. Fichiers Parcoursup
fichiers = {
    2022: "fr-esr-parcoursup_2022.csv",
    2023: "fr-esr-parcoursup_2023.csv",
    2024: "fr-esr-parcoursup_2024.csv",
    2025: "fr-esr-parcoursup.csv"
}

# 2. Colonnes sélectionnées (position -> nouveau nom)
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
    112: "taux_acces",
    116: "id_paysage"
}

# 3. Explorer chaque année
for annee, fichier in fichiers.items():

    print(f"\n{'=' * 45}")
    print(f"PARCOURSUP {annee}")
    print("=" * 45)

    df = pd.read_csv(
        dossier_donnees_brutes / fichier,
        sep=";",
        encoding="utf-8",
        encoding_errors="replace",
        low_memory=False
    )

    print("Dimensions originales :", df.shape)

    # Vérifier les positions avant de sélectionner
    if len(df.columns) <= max(colonnes):
        print("ERREUR : nombre de colonnes insuffisant")
        continue

    df_selection = df.iloc[:, list(colonnes.keys())].copy()
    df_selection.columns = list(colonnes.values())

    print("Dimensions après sélection :", df_selection.shape)

    # 4. Valeurs manquantes
    bilan = pd.DataFrame({
        "Manquantes": df_selection.isna().sum(),
        "Pourcentage (%)": (
            df_selection.isna().mean() * 100
        ).round(2)
    })

    print("\nVALEURS MANQUANTES")
    print(bilan.to_string())

    # 5. Types de données
    print("\nTYPES DES COLONNES")
    print(df_selection.dtypes.to_string())

    # 6. Contrôles de cohérence
    print("\nCONTROLES DE COHERENCE")

    print("Capacités négatives :",
          (df_selection["capacite"] < 0).sum())

    print("Capacités nulles :",
          (df_selection["capacite"] == 0).sum())

    print("Candidats négatifs :",
          (df_selection["nb_candidats"] < 0).sum())

    print("Propositions négatives :",
          (df_selection["nb_propositions"] < 0).sum())

    print("Taux inférieurs à 0 :",
          (df_selection["taux_acces"] < 0).sum())

    print("Taux supérieurs à 100 :",
          (df_selection["taux_acces"] > 100).sum())

    # 7. Doublons
    print("\nDOUBLONS")

    print("Lignes identiques :",
          df_selection.duplicated().sum())

    print("Codes formation répétés :",
          df_selection.duplicated(
              subset=["code_formation"]
          ).sum())

print("\nEXPLORATION TERMINEE")
