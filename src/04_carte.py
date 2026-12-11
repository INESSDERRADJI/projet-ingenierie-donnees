"""
04_carte.py
===========
ETAPE 4 : generer la carte interactive (carte.html) a partir de etablissements_2022.geojson.

La page est autonome : les donnees sont integrees dans le HTML, un double-clic suffit
pour l'ouvrir (connexion internet necessaire pour le fond de carte et Leaflet).
Relancer ce script apres chaque regeneration du dataset.

Ordre d'execution complet :
    harmonise.py -> preparation_jointures.py -> 01_ajustement.py
    -> 02_jointures_json.py -> 03_validation.py -> 04_carte.py
"""

import json
from pathlib import Path

dossier = Path(__file__).resolve().parents[1] / "output"

with open(dossier / "etablissements_2022.geojson", encoding="utf-8") as f:
    geojson = json.load(f)

# "</" est echappe pour que les donnees ne puissent pas fermer la balise <script>
donnees = json.dumps(geojson, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

MODELE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Enseignement supérieur : sélectivité, insertion et loyers (2022)</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet.markercluster/1.5.3/MarkerCluster.min.css">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet.markercluster/1.5.3/MarkerCluster.Default.min.css">
<style>
  :root { --fond:#ffffff; --texte:#1f2933; --discret:#6b7785; --trait:#e1e5ea; --accent:#253494; }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body { font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: var(--texte);
         display: grid; grid-template-columns: 290px minmax(0, 1fr) 340px; }
  aside { padding: 16px; overflow-y: auto; border-right: 1px solid var(--trait); background: var(--fond); }
  h1 { font-size: 17px; line-height: 1.3; margin: 0 0 4px; }
  .sous { color: var(--discret); font-size: 12.5px; margin: 0 0 14px; }
  label { display: block; font-size: 12px; font-weight: 600; margin: 12px 0 4px; }
  select, input[type=search] { width: 100%; padding: 7px 8px; font-size: 13px; border: 1px solid var(--trait);
         border-radius: 6px; background: #fff; color: inherit; }
  button { margin-top: 14px; padding: 7px 10px; font-size: 13px; border: 1px solid var(--trait);
           background: #fff; border-radius: 6px; cursor: pointer; width: 100%; }
  button:hover { background: #f4f6f8; }
  #compteur { margin: 10px 0 0; font-size: 12px; color: var(--discret); }
  .legende { list-style: none; padding: 0; margin: 4px 0 0; font-size: 12px; }
  .legende li { display: flex; align-items: center; gap: 7px; margin: 4px 0; }
  .legende .point-etablissement { width: 10px; height: 10px; flex: none; }
  .titre-legende { margin: 16px 0 0; font-size: 12px; }
  #carte { height: 100%; width: 100%; min-height: 0; }
  #details-etablissement { min-height: 0; padding: 16px; overflow-y: auto;
    border-left: 1px solid var(--trait); background: var(--fond); }
  #details-etablissement h2 { font-size: 15px; margin: 0 0 4px; }
  #details-etablissement section { border-top: 1px solid var(--trait); margin-top: 12px; padding-top: 8px; }
  #details-etablissement h3 { margin: 0 0 5px; font-size: 13px; }
  .point-etablissement { background: var(--couleur, #475569); border: 1px solid #222; border-radius: 50%; }
  .licence { --couleur: #2563eb; }
  .master { --couleur: #9333ea; }
  .but { --couleur: #059669; }
  .bts { --couleur: #ea580c; }
  .autres { --couleur: #be185d; }
  .plusieurs { --couleur: #475569; }
  .marker-cluster-small, .marker-cluster-medium, .marker-cluster-large { background-color: rgba(107,119,133,.35); }
  .marker-cluster-small div, .marker-cluster-medium div, .marker-cluster-large div
    { background-color: rgba(75,85,99,.85); color: #fff; font-weight: 600; }
  .fiche h3 { margin: 0 0 2px; font-size: 14.5px; }
  .fiche .sous { margin: 0 0 8px; }
  .fiche h4 { margin: 10px 0 3px; font-size: 11px; text-transform: uppercase; letter-spacing: .04em; color: var(--discret); }
  .fiche dl { margin: 0; display: grid; grid-template-columns: 1fr auto; gap: 2px 12px; font-size: 12.5px; }
  .fiche dt { color: var(--discret); }
  .fiche dd { margin: 0; text-align: right; font-weight: 600; }
  .nd { color: #9aa5b1; font-weight: 400; font-style: italic; }
  .badges { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 4px; }
  .badge { font-size: 10.5px; padding: 1px 6px; border-radius: 9px; background: #e8edf7; color: var(--accent); }
  @media (max-width: 900px) {
    body { height: auto; min-height: 100%; grid-template-columns: 1fr; grid-template-rows: auto minmax(320px, 55vh) auto; }
    aside { border-right: 0; border-bottom: 1px solid var(--trait); }
    #details-etablissement { border-left: 0; border-top: 1px solid var(--trait); max-height: 55vh; }
  }
</style>
</head>
<body>
<aside>
  <h1>Enseignement supérieur : sélectivité, insertion et loyers</h1>
  <p class="sous">Données 2022 · un point = un établissement</p>

  <label for="recherche">Établissement ou commune</label>
  <input id="recherche" type="search" placeholder="Nom d'établissement ou commune">

  <label for="region">Région</label>
  <select id="region"></select>

  <label for="type">Type d'établissement</label>
  <select id="type"></select>

  <label for="recherche-formation">Formation ou spécialité</label>
  <input id="recherche-formation" type="search" placeholder="Ex. BUT Informatique">

  <label for="type-formation">Type de formation</label>
  <select id="type-formation"></select>

  <button id="reinit" type="button">Réinitialiser les filtres</button>
  <p id="compteur" aria-live="polite"></p>
  <h2 class="titre-legende">Types de formation</h2>
  <ul id="legende" class="legende"></ul>

</aside>
<div id="carte"></div>
<div id="details-etablissement" class="fiche" role="region" aria-label="Détails de l'établissement" tabindex="0">
  <p class="sous">Sélectionnez un établissement sur la carte.</p>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet.markercluster/1.5.3/leaflet.markercluster.min.js"></script>
<script>
const DONNEES = __DONNEES__;

const echapper = (t) => String(t).replace(/[&<>"']/g,
  (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const normaliser = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const nombre = (v, dec = 0) => v.toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
const valeur = (v, dec = 0, unite = "") =>
  v === null || v === undefined ? '<span class="nd">Non disponible</span>' : nombre(v, dec) + unite;

const entites = DONNEES.features;

// --- Carte --------------------------------------------------------------
const carte = L.map("carte", {
  minZoom: 2,
  maxBounds: [[-85.0511, -180], [85.0511, 180]],
  maxBoundsViscosity: 1,
}).setView([46.6, 2.5], 6);
// Fonds de carte sans cle d'API, au choix dans le menu en haut a droite.
// (CARTO exige desormais une cle ; tile.openstreetmap.org bloque les pages ouvertes en double-clic.)
const fondGris = L.tileLayer(
  "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
  noWrap: true, maxZoom: 16, attribution: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ" });
const fondOsmFr = L.tileLayer("https://{s}.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png", {
  noWrap: true, subdomains: "abc", maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, OpenStreetMap France' });
const fondOsm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  noWrap: true, maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' });
fondGris.addTo(carte);
L.control.layers({ "Gris clair (Esri)": fondGris, "OpenStreetMap France": fondOsmFr,
                   "OpenStreetMap (via serveur local)": fondOsm }, null, { position: "topright" }).addTo(carte);
const groupe = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 40 });
carte.addLayer(groupe);

// --- Panneau de détails --------------------------------------------------
let etablissementSelectionne = null;
let formationSelectionnee = null;

function section(titre, lignes) {
  const contenu = lignes.every(([, mesure]) => mesure == null)
    ? '<p class="sous">Données non disponibles</p>'
    : '<dl>' + lignes.map(([libelle, mesure, dec, unite]) =>
        `<dt>${libelle}</dt><dd>${valeur(mesure, dec, unite)}</dd>`).join("") + '</dl>';
  return `<section><h3>${titre}</h3>${contenu}</section>`;
}

function afficherIndicateurs() {
  const f = etablissementSelectionne.resultats.find((formation) =>
    formation.code_formation === formationSelectionnee);
  el("indicateurs-formation").innerHTML = [
    section("Parcoursup", [
      ["Capacité d’accueil", f.capacite],
      ["Candidatures", f.nb_candidats],
      ["Taux d’accès", f.taux_acces_pct, 1, " %"],
    ]),
    section("InserSup", [
      ["Emploi salarié en France à 12 mois", f.taux_emploi_12m_pondere, 1, " %"],
      ["Emploi stable à 12 mois", f.taux_emploi_stable_12m_pondere, 1, " %"],
      ["Salaire mensuel net indicatif", f.salaire_median_12m_pondere, 0, " €"],
    ]),
    section("SISE", [["Diplômes délivrés dans la discipline", f.nb_diplomes_discipline]]),
    f.part_loyer_salaire_discipline_pct == null ? "" : section("Budget logement", [
      ["Part estimée du loyer dans le salaire", f.part_loyer_salaire_discipline_pct, 1, " %"],
    ]),
  ].join("");
}

function afficherDetails() {
  const panneau = el("details-etablissement");
  if (!etablissementSelectionne) {
    panneau.innerHTML = '<p class="sous">Sélectionnez un établissement sur la carte.</p>';
    return;
  }
  const { p, resultats } = etablissementSelectionne;
  const sources = [["referentiel", "Référentiel"], ["parcoursup", "Parcoursup"],
                   ["insersup", "InserSup"], ["sise", "SISE"], ["loyers", "Loyers"]];
  const badges = sources.filter(([cle]) => p.couverture[cle])
    .map(([, nom]) => `<span class="badge">${nom}</span>`).join("");
  const lieu = [p.commune, p.region].filter(Boolean).map(echapper).join(", ");
  const type = [p.type_etablissement, p.statut].filter(Boolean).map(echapper).join(" · ");
  const loyers = section("Loyers de la commune de référence", [
    ["1 à 2 pièces", p.loyer_1_2_pieces_eur_m2, 2, " €/m²"],
    ["3 pièces et plus", p.loyer_3_pieces_plus_eur_m2, 2, " €/m²"],
    ["Studio de 30 m² estimé", p.loyer_studio_30m2_estime_eur, 0, " €"],
  ]);
  const options = resultats.map((f) => {
    const libelle = f.specialite && f.specialite !== f.filiere
      ? `${f.filiere} · ${f.specialite}` : f.filiere;
    return `<option value="${echapper(f.code_formation)}">${echapper(libelle)}</option>`;
  }).join("");
  panneau.innerHTML = `
    <h2>${echapper(p.nom || p.uai)}</h2>
    <p class="sous">${type ? type + "<br>" : ""}${lieu ? lieu + " · " : ""}UAI ${echapper(p.uai)}</p>
    ${badges ? `<div class="badges">${badges}</div>` : ""}
    ${loyers}
    ${resultats.length ? `
      <label for="formation-selection">Formation (${resultats.length})</label>
      <select id="formation-selection">${options}</select>
      <div id="indicateurs-formation"></div>`
      : '<section><h3>Formations</h3><p class="sous">Aucune formation Parcoursup disponible.</p></section>'}
`;
  if (!resultats.length) {
    formationSelectionnee = null;
    return;
  }
  if (!resultats.some((f) => f.code_formation === formationSelectionnee)) {
    formationSelectionnee = resultats[0].code_formation;
  }
  const choix = el("formation-selection");
  choix.value = formationSelectionnee;
  choix.addEventListener("change", () => {
    formationSelectionnee = choix.value;
    afficherIndicateurs();
  });
  afficherIndicateurs();
}

// --- Filtres et affichage -----------------------------------------------
const el = (id) => document.getElementById(id);
function remplirListe(id, titre, valeurs) {
  el(id).innerHTML = `<option value="">${titre}</option>` +
    [...new Set(valeurs.filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr"))
      .map((v) => `<option value="${echapper(v)}">${echapper(v)}</option>`).join("");
}
remplirListe("region", "Toutes les régions", entites.map((f) => f.properties.region));
remplirListe("type", "Tous les types", entites.map((f) => f.properties.type_etablissement));

remplirListe("type-formation", "Tous les types de formation",
  entites.flatMap((f) => f.properties.formations.map((formation) => formation.type_formation)));

const typesCouleur = [
  ["licence", "Licence"],
  ["master", "Master"],
  ["but", "BUT"],
  ["bts", "BTS"],
  ["autres", "Autres types"],
  ["plusieurs", "Plusieurs types"],
];
const icones = new Map(typesCouleur.map(([classe]) => [
  classe, L.divIcon({ className: `point-etablissement ${classe}`, iconSize: [14, 14] }),
]));
el("legende").innerHTML = typesCouleur.map(([classe, nom]) =>
  `<li><span class="point-etablissement ${classe}" aria-hidden="true"></span>${nom}</li>`).join("");

function couleurFormations(formations) {
  const types = new Set(formations.map((f) => normaliser(f.type_formation)).filter(Boolean));
  if (types.size > 1) return "plusieurs";
  const type = types.values().next().value || "";
  if (/^(licence|master|but|bts)(?:\b|$)/.test(type)) return type.split(/\W/, 1)[0];
  return "autres";
}

const index = entites.map((f) => {
  const p = f.properties;
  const [lon, lat] = f.geometry.coordinates;
  const marqueur = L.marker([lat, lon], {
    icon: icones.get("autres"),
  }).bindTooltip(echapper(p.nom || p.uai));
  const entree = {
    p,
    marqueur,
    recherche: normaliser([p.nom, p.commune].filter(Boolean).join(" ")),
    formations: p.formations.map((formation) => ({
      formation,
      recherche: normaliser([formation.type_formation, formation.filiere, formation.specialite]
        .filter(Boolean).join(" ")),
    })),
    resultats: [],
    couleur: "autres",
  };
  marqueur.on("click", () => {
    if (etablissementSelectionne !== entree) formationSelectionnee = null;
    etablissementSelectionne = entree;
    el("details-etablissement").scrollTop = 0;
    afficherDetails();
  });
  return entree;
});

function afficher() {
  const region = el("region").value;
  const type = el("type").value;
  const typeFormation = el("type-formation").value;
  const recherche = normaliser(el("recherche").value.trim());
  const mots = normaliser(el("recherche-formation").value.trim()).split(/\s+/).filter(Boolean);
  const filtreFormation = typeFormation || mots.length;

  const marqueurs = [];
  for (const entree of index) {
    const { p } = entree;
    if (region && p.region !== region) continue;
    if (type && p.type_etablissement !== type) continue;
    if (recherche && !entree.recherche.includes(recherche)) continue;

    entree.resultats = entree.formations
      .filter(({ formation, recherche }) =>
        (!typeFormation || formation.type_formation === typeFormation)
        && mots.every((mot) => recherche.includes(mot)))
      .map(({ formation }) => formation);

    if (filtreFormation && !entree.resultats.length) continue;
    const couleur = couleurFormations(entree.resultats);
    if (couleur !== entree.couleur) {
      entree.marqueur.setIcon(icones.get(couleur));
      entree.couleur = couleur;
    }
    marqueurs.push(entree.marqueur);
  }

  groupe.clearLayers();
  groupe.addLayers(marqueurs);
  if (etablissementSelectionne) {
    if (!marqueurs.includes(etablissementSelectionne.marqueur)) {
      etablissementSelectionne = null;
      formationSelectionnee = null;
    }
    afficherDetails();
  }
  const n = marqueurs.length;
  el("compteur").textContent = `${n.toLocaleString("fr-FR")} établissement${n > 1 ? "s" : ""}`;
}

const filtres = ["region", "type", "type-formation"];
const recherches = ["recherche", "recherche-formation"];
let delaiRecherche;
for (const id of filtres) el(id).addEventListener("change", afficher);
for (const id of recherches) {
  el(id).addEventListener("input", () => {
    clearTimeout(delaiRecherche);
    delaiRecherche = setTimeout(afficher, 120);
  });
}
el("reinit").addEventListener("click", () => {
  clearTimeout(delaiRecherche);
  for (const id of [...filtres, ...recherches]) el(id).value = "";
  afficher();
});
afficher();
</script>
</body>
</html>
"""

sortie = dossier / "carte.html"
sortie.write_text(MODELE.replace("__DONNEES__", donnees), encoding="utf-8")
print(f"carte.html : {len(geojson['features'])} etablissements, {sortie.stat().st_size / 1e3:.0f} Ko")
print("Ouvrez carte.html dans un navigateur (connexion internet necessaire).")
