# nettoyage_loyers.py : nettoie les loyers (1 a 2 pieces et 3 pieces ou plus).

from pathlib import Path

import pandas as pd

racine_projet = Path(__file__).resolve().parents[2]
dossier_brut = racine_projet / "data" / "raw"
dossier_nettoye = racine_projet / "data" / "cleaned"

# Suffixes des fichiers bruts par millesime.
suffixes = {"2022": " (4)", "2023": " (2)", "2024": " (1)", "2025": ""}

print("Début du traitement CSV avec différenciation des types de logements...")

# On crée une fonction pour ne pas répéter le code de nettoyage deux fois
def traiter_fichier(chemin_fichier, annee, type_logement):
    # 1. Chargement
    df = pd.read_csv(chemin_fichier, sep=";", encoding="latin-1")
    
    # 2. Sélection et renommage
    df = df[['INSEE_C', 'LIBGEO', 'loypredm2']].rename(columns={
        'INSEE_C': 'code_insee',
        'LIBGEO': 'nom_commune',
        'loypredm2': 'loyer_m2'
    })
    
    # 3. Nettoyage
    df = df.dropna(subset=['loyer_m2'])
    if df['loyer_m2'].dtype == 'O': 
        df['loyer_m2'] = df['loyer_m2'].str.replace(',', '.').astype(float)
        
    df['code_insee'] = df['code_insee'].astype(str).str.zfill(5)
    
    # 4. Ajout des nouvelles colonnes
    df['type_logement'] = type_logement
    df['annee'] = annee
    df['source'] = "Data.gouv - Carte des loyers"
    
    return df

# Vérifier les chemins avant de produire les fichiers.
fichiers_par_annee = {}
for annee, suffixe in suffixes.items():
    fichier_app12 = dossier_brut / f"pred-app12-mef-dhup{suffixe}.csv"
    fichier_app3 = dossier_brut / f"pred-app3-mef-dhup{suffixe}.csv"
    fichier_sortie = dossier_nettoye / f"loyers_{annee}_propre.csv"
    for fichier in (fichier_app12, fichier_app3):
        if not fichier.is_file():
            raise FileNotFoundError(fichier)
    if fichier_sortie.exists():
        raise FileExistsError(fichier_sortie)
    fichiers_par_annee[annee] = (fichier_app12, fichier_app3, fichier_sortie)

for annee, (fichier_app12, fichier_app3, fichier_sortie) in fichiers_par_annee.items():
    df_petit = traiter_fichier(fichier_app12, annee, "1 à 2 pièces")
    df_grand = traiter_fichier(fichier_app3, annee, "3 pièces et plus")
    df_final_annee = pd.concat([df_petit, df_grand], ignore_index=True)
    df_final_annee = df_final_annee.sort_values(by=['code_insee', 'type_logement'])
    df_final_annee.to_csv(fichier_sortie, index=False, encoding="utf-8-sig", sep=";", mode="x")
    print(f"--> Fichier créé : {fichier_sortie} ({len(df_final_annee)} lignes)")

print("\nOpération terminée !")