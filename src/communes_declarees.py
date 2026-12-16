"""Correspondance déclarative uniquement, indépendante du contrôle des points GPS."""

import csv
import hashlib
import unicodedata
from collections import defaultdict


def normaliser_commune(nom):
    texte = (nom or "").casefold().replace("œ", "oe")
    texte = unicodedata.normalize("NFD", texte)
    return " ".join("".join(c for c in texte if not unicodedata.combining(c)).split())


def codes_uniques(racine, empreinte):
    """Un même code unique pour le nom et le département dans les deux tables."""
    chemin = racine / "data/raw/commune_2022.csv"
    if hashlib.sha256(chemin.read_bytes()).hexdigest() != empreinte:
        raise ValueError("Empreinte du COG 2022 incorrecte")
    cog = defaultdict(set)
    departements = {}
    with chemin.open(encoding="utf-8-sig", newline="") as fichier:
        for r in csv.DictReader(fichier):
            if r["TYPECOM"] in ("COM", "ARM"):
                cog[normaliser_commune(r["LIBELLE"]), r["DEP"]].add(r["COM"])
                departements[r["COM"]] = r["DEP"]

    loyers = defaultdict(set)
    chemin = racine / "data/intermediate/loyers_communes.csv"
    with chemin.open(encoding="utf-8-sig", newline="") as fichier:
        for r in csv.DictReader(fichier, delimiter=";"):
            code = r["code_commune"]
            nom = r["nom_commune"].translate({0x8C: "Œ", 0x9C: "œ"})
            if code in departements:
                loyers[normaliser_commune(nom), departements[code]].add(code)
    return {cle: next(iter(codes)) for cle, codes in cog.items()
            if len(codes) == 1 and loyers.get(cle) == codes}
