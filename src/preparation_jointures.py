# preparation_jointures.py : prepare les jointures (loyers par commune, table des UAI, correspondance des disciplines).
# Ne fusionne pas encore les sources.

import pandas as pd
import unicodedata
from pathlib import Path

# PREPARATION DES JOINTURES (sans fusionner les 5 sources)
racine_projet = Path(__file__).resolve().parents[1]
dossier_harmonise = racine_projet / "data" / "harmonized"
dossier_intermediaire = racine_projet / "data" / "intermediate"


def lire(nom):
    return pd.read_csv(dossier_harmonise / nom, sep=';', encoding='utf-8-sig', dtype=str)


def normaliser(valeur):
    if pd.isna(valeur):
        return ''
    texte = unicodedata.normalize('NFKD', str(valeur).strip().lower())
    return ' '.join(''.join(c for c in texte if not unicodedata.combining(c)).split())


def enregistrer(df, nom):
    df.to_csv(dossier_intermediaire / nom, sep=';', index=False, encoding='utf-8-sig')
    print(f'  {nom} : {len(df)} lignes, {len(df.columns)} colonnes')


# 1. Lire les cinq fichiers harmonises.
parcoursup = lire('parcoursup_2022_harmonise.csv')
referentiel = lire('referentiel_harmonise.csv')
loyers = lire('loyers_2022_harmonise.csv')
insersup = lire('insersup_2022_harmonise.csv')
sise = lire('sise_2022_harmonise.csv')

# 2. Loyers : deux categories -> deux colonnes, une seule ligne par commune.
print('\n1. LOYERS')
if loyers.duplicated(['code_commune', 'type_logement']).any():
    raise ValueError('Doublons commune/type de logement dans les loyers')
loyers['loyer_m2'] = pd.to_numeric(loyers['loyer_m2'], errors='coerce')
loyers_prep = loyers.pivot(index='code_commune', columns='type_logement', values='loyer_m2').reset_index()
loyers_prep = loyers_prep.rename(columns={
    '1 à 2 pièces': 'loyer_1_2_pieces',
    '3 pièces et plus': 'loyer_3_pieces_plus',
})
loyers_prep.columns.name = None
attendues = ['code_commune', 'loyer_1_2_pieces', 'loyer_3_pieces_plus']
if not set(attendues).issubset(loyers_prep.columns):
    raise ValueError('Categories de logements non reconnues')
enregistrer(loyers_prep[attendues], 'loyers_2022_prepares.csv')

# 3. Referentiel : un seul code UAI par ligne, y compris les seconds codes.
print('\n2. CORRESPONDANCE UAI')
uai1 = referentiel[['code_uai', 'etablissement', 'code_commune']].copy()
uai1['code_uai_principal'] = uai1['code_uai']
uai1['origine_uai'] = 'principal'
uai2 = referentiel[['code_uai_2', 'etablissement', 'code_commune', 'code_uai']].copy()
uai2 = uai2.rename(columns={'code_uai_2': 'code_uai', 'code_uai': 'code_uai_principal'})
uai2['origine_uai'] = 'secondaire'
correspondance_uai = pd.concat([uai1, uai2], ignore_index=True)
correspondance_uai = correspondance_uai.dropna(subset=['code_uai'])
correspondance_uai = correspondance_uai[correspondance_uai['code_uai'].str.strip().ne('')]
if correspondance_uai['code_uai'].duplicated().any():
    raise ValueError('Un UAI correspond a plusieurs lignes du referentiel')
enregistrer(correspondance_uai, 'correspondance_uai.csv')

# 4. Correspondance automatique des disciplines.
# On utilise ENSEMBLE la filière et la spécialité de Parcoursup.
print('\n3. DISCIPLINES PARCOURSUP')
champs = ['code_secteur_disciplinaire', 'secteur_disciplinaire']
d_i = insersup[champs].dropna().drop_duplicates()
d_s = sise[champs].dropna().drop_duplicates()
codes_communs = set(d_i['code_secteur_disciplinaire']) & set(d_s['code_secteur_disciplinaire'])

secteurs = pd.concat([d_i, d_s], ignore_index=True)
secteurs = secteurs[secteurs['code_secteur_disciplinaire'].isin(codes_communs)].copy()
secteurs['texte'] = secteurs['secteur_disciplinaire'].map(normaliser)
secteurs = secteurs[secteurs.groupby('texte')['code_secteur_disciplinaire'].transform('nunique').eq(1)]
dictionnaire = dict(zip(secteurs['texte'], secteurs['code_secteur_disciplinaire']))

# Equivalences simples : uniquement pour les intitulés EXACTS.
equivalences = {
    'droit': '36',
    'psychologie': '32',
    'sociologie': '33',
    'economie': '38',
    'sciences economiques': '38',
    'gestion': '39',
    'sciences de gestion': '39',
    'philosophie': '26',
    'science politique': '37',
    'sciences politiques': '37',
    'sciences de la vie': '06',
    'sciences du langage': '17',
    "sciences de l'education": '34',
    'information et communication': '35',
    'administration economique et sociale': '40',
    'sciences et techniques des activites physiques et sportives': '10',
    'staps': '10',
    'physique, chimie': '43',
    'physique-chimie': '43',
    'genie civil': '12',
    'genie mecanique et productique': '11',
    'electrotechnique': '15',
}

def trouver_code(intitule):
    texte = normaliser(intitule)
    code = dictionnaire.get(texte, equivalences.get(texte))
    return code if code in codes_communs else None

formations = parcoursup[['filiere', 'specialite_formation']].drop_duplicates().copy()
formations['code_secteur_disciplinaire'] = pd.NA
formations['disciplines_possibles'] = ''
formations['statut'] = 'non_associe'

for indice, ligne in formations.iterrows():
    filiere = normaliser(ligne['filiere'])
    specialite = ligne['specialite_formation']
    code = trouver_code(specialite)

    # Double licence : lire les DEUX mentions dans le nom de la filiere.
    if filiere.startswith('double licence - '):
        mentions = filiere[len('double licence - '):].split(' - ', 1)[0]
        parties = [partie.strip() for partie in mentions.split(' / ')]
        codes = [trouver_code(partie) for partie in parties]

        if len(parties) == 2 and all(codes):
            formations.at[indice, 'disciplines_possibles'] = ' | '.join(codes)
            if codes[0] == codes[1]:
                formations.at[indice, 'code_secteur_disciplinaire'] = codes[0]
                formations.at[indice, 'statut'] = 'associe'
            else:
                # Deux disciplines, mais PAS de double comptage des candidats.
                formations.at[indice, 'statut'] = 'double_discipline'
        continue

    # Licence avec DU complementaire : garder la discipline de la licence.
    if 'double diplome' in filiere:
        if 'diplome universitaire' in filiere and code:
            formations.at[indice, 'code_secteur_disciplinaire'] = code
            formations.at[indice, 'statut'] = 'associe'
        continue

    # Un portail est trop large pour attribuer une discipline unique.
    if 'portail' in filiere or 'pluridisciplinaire' in filiere:
        continue

    # Formation simple, specialite identique ou equivalence explicite.
    if code:
        formations.at[indice, 'code_secteur_disciplinaire'] = code
        formations.at[indice, 'statut'] = 'associe'

assert not formations.duplicated(['filiere', 'specialite_formation']).any()
assert formations.loc[formations['statut'].eq('double_discipline'), 'code_secteur_disciplinaire'].isna().all()
enregistrer(formations, 'correspondance_disciplines.csv')
print('  Statuts :', formations['statut'].value_counts().to_dict())
print('  Aucune validation manuelle requise : cas incertains sans code.')

# 5. Controles : une ligne de loyers par commune apres le pivot.
assert not loyers_prep['code_commune'].duplicated().any()
print('\nTERMINE : 3 CSV prepares. Aucune jointure effectuee.')
print('Les cinq fichiers harmonises restent inchanges.')
