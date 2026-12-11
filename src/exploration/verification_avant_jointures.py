
import pandas as pd
from pathlib import Path

# ==========================================
# 1. CHARGEMENT DES FICHIERS
# ==========================================

dossier = Path(__file__).resolve().parents[2] / "data" / "harmonized"

def charger(nom):
    return pd.read_csv(
        dossier / nom,
        sep=";",
        encoding="utf-8-sig",
        dtype=str
    )

parcoursup = charger("parcoursup_2022_harmonise.csv")
referentiel = charger("referentiel_harmonise.csv")
loyers = charger("loyers_2022_harmonise.csv")
insersup = charger("insersup_2022_harmonise.csv")
sise = charger("sise_2022_harmonise.csv")

datasets = {
    "Parcoursup": parcoursup,
    "Référentiel": referentiel,
    "Loyers": loyers,
    "InserSup": insersup,
    "SISE": sise
}

# Fonction pour récupérer les codes non vides
def codes(df, colonne):
    valeurs = df[colonne].dropna().str.strip().str.upper()
    return set(valeurs[valeurs != ""])


# ==========================================
# 2. STRUCTURE ET VALEURS MANQUANTES
# ==========================================

print("\n===== 1. STRUCTURE =====")

for nom, df in datasets.items():
    print(f"{nom} : {len(df)} lignes, {len(df.columns)} colonnes")

print("\n===== 2. IDENTIFIANTS MANQUANTS =====")

for nom, df in datasets.items():

    cles = [
        c for c in [
            "code_uai",
            "code_uai_2",
            "code_commune",
            "code_secteur_disciplinaire"
        ]
        if c in df.columns
    ]

    print(f"\n{nom}")

    for cle in cles:
        manquants = (
            df[cle].isna()
            | df[cle].fillna("").str.strip().eq("")
        ).sum()

        print(f"  {cle} : {manquants} manquants")


# ==========================================
# 3. CODES UAI COMMUNS
# ==========================================

print("\n===== 3. CODES UAI COMMUNS =====")

uai_p = codes(parcoursup, "code_uai")
uai_i = codes(insersup, "code_uai")
uai_s = codes(sise, "code_uai")

# Le référentiel possède deux codes UAI
uai_r = (
    codes(referentiel, "code_uai")
    | codes(referentiel, "code_uai_2")
)

print("Codes distincts :")
print("Parcoursup :", len(uai_p))
print("InserSup :", len(uai_i))
print("SISE :", len(uai_s))
print("Référentiel :", len(uai_r))

print("\nCodes communs :")
print("Parcoursup / Référentiel :", len(uai_p & uai_r))
print("Parcoursup / InserSup :", len(uai_p & uai_i))
print("Parcoursup / SISE :", len(uai_p & uai_s))
print("InserSup / SISE :", len(uai_i & uai_s))
print("InserSup / Référentiel :", len(uai_i & uai_r))
print("SISE / Référentiel :", len(uai_s & uai_r))

print(
    "Communs aux 4 datasets :",
    len(uai_p & uai_i & uai_s & uai_r)
)


# ==========================================
# 4. CODES COMMUNE ET LOYERS
# ==========================================

print("\n===== 4. REFERENTIEL / LOYERS =====")

communes_r = codes(referentiel, "code_commune")
communes_l = codes(loyers, "code_commune")

print("Communes référentiel :", len(communes_r))
print("Communes loyers :", len(communes_l))
print("Communes communes :", len(communes_r & communes_l))
print("Communes sans correspondance :", len(communes_r - communes_l))

print("\nNombre de lignes de loyers par commune :")
print(
    loyers.groupby("code_commune")
    .size()
    .value_counts()
    .sort_index()
    .to_string()
)


# ==========================================
# 5. CODES DISCIPLINAIRES
# ==========================================

print("\n===== 5. DISCIPLINES INSERSUP / SISE =====")

secteur = "code_secteur_disciplinaire"

secteurs_i = codes(insersup, secteur)
secteurs_s = codes(sise, secteur)

print("Codes InserSup :", len(secteurs_i))
print("Codes SISE :", len(secteurs_s))
print("Codes communs :", len(secteurs_i & secteurs_s))

print("Uniquement InserSup :", sorted(secteurs_i - secteurs_s))
print("Uniquement SISE :", sorted(secteurs_s - secteurs_i))

# Afficher les intitulés associés aux codes
for nom, df in [("InserSup", insersup), ("SISE", sise)]:

    colonnes_libelles = [
        c for c in df.columns
        if "secteur" in c.lower()
        and c != secteur
    ]

    if colonnes_libelles:
        print(f"\n{nom} - exemples de codes et libellés :")
        print(
            df[[secteur, colonnes_libelles[0]]]
            .drop_duplicates()
            .head(10)
            .to_string(index=False)
        )


# ==========================================
# 6. RISQUES DE DOUBLONS
# ==========================================

print("\n===== 6. REPETITION DES CLES =====")

# Vérifier les deux codes UAI du référentiel
codes_ref = pd.concat([
    referentiel["code_uai"],
    referentiel["code_uai_2"]
]).dropna()

print(
    "UAI répétés dans le référentiel :",
    codes_ref.duplicated().sum()
)

# Vérifier les couples établissement + discipline
cles = ["code_uai", "code_secteur_disciplinaire"]

print(
    "Couples UAI + secteur répétés InserSup :",
    insersup.duplicated(subset=cles).sum()
)

print(
    "Couples UAI + secteur répétés SISE :",
    sise.duplicated(subset=cles).sum()
)

print(
    "Couples commune + type logement répétés :",
    loyers.duplicated(
        subset=["code_commune", "type_logement"]
    ).sum()
)


# ==========================================
# 7. VERIFIER LES ANNEES
# ==========================================

print("\n===== 7. ANNEES PRESENTES =====")

for nom, df, colonne in [
    ("Parcoursup", parcoursup, "annee"),
    ("InserSup", insersup, "promotion"),
    ("SISE", sise, "annee"),
    ("Loyers", loyers, "annee")
]:
    print(
        nom, ":",
        sorted(df[colonne].dropna().unique())
    )


# ==========================================
# 8. BILAN
# ==========================================

print("\n===== VERIFICATION TERMINEE =====")
print("Aucun fichier n'a été modifié.")
