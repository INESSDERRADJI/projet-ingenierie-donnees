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

dossier = Path(__file__).resolve().parent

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
         display: grid; grid-template-columns: 310px 1fr; }
  aside { padding: 16px; overflow-y: auto; border-right: 1px solid var(--trait); background: var(--fond); }
  h1 { font-size: 17px; line-height: 1.3; margin: 0 0 4px; }
  .sous { color: var(--discret); font-size: 12.5px; margin: 0 0 14px; }
  label { display: block; font-size: 12px; font-weight: 600; margin: 12px 0 4px; }
  select, input[type=search] { width: 100%; padding: 7px 8px; font-size: 13px; border: 1px solid var(--trait);
         border-radius: 6px; background: #fff; color: inherit; }
  .case { display: flex; gap: 6px; align-items: center; font-weight: 400; margin-top: 10px; }
  button { margin-top: 14px; padding: 7px 10px; font-size: 13px; border: 1px solid var(--trait);
           background: #fff; border-radius: 6px; cursor: pointer; width: 100%; }
  button:hover { background: #f4f6f8; }
  #compteur { margin: 14px 0 0; font-size: 13px; font-weight: 600; }
  .note { color: var(--discret); font-size: 11.5px; line-height: 1.45; margin-top: 16px; }
  #carte { height: 100%; width: 100%; }
  .legende { background: #fff; padding: 9px 11px; border-radius: 6px; box-shadow: 0 1px 5px rgba(0,0,0,.25);
             font-size: 12px; line-height: 1.5; }
  .legende b { display: block; margin-bottom: 4px; }
  .puce { display: inline-block; width: 12px; height: 12px; border-radius: 50%; border: 1px solid #333;
          margin-right: 6px; vertical-align: -2px; }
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
  .badge.absent { background: #f1f3f5; color: #9aa5b1; text-decoration: line-through; }
  @media (max-width: 760px) { body { grid-template-columns: 1fr; grid-template-rows: auto 1fr; }
                              aside { border-right: 0; border-bottom: 1px solid var(--trait); max-height: 42vh; } }
</style>
</head>
<body>
<aside>
  <h1>Enseignement supérieur : sélectivité, insertion et loyers</h1>
  <p class="sous">Données 2022 · un point = un établissement</p>

  <label for="indicateur">Couleur des points</label>
  <select id="indicateur"></select>

  <label for="recherche">Rechercher</label>
  <input id="recherche" type="search" placeholder="Nom d'établissement ou commune">

  <label for="region">Région</label>
  <select id="region"></select>

  <label for="type">Type d'établissement</label>
  <select id="type"></select>

  <label for="statut">Statut</label>
  <select id="statut"></select>

  <label class="case"><input type="checkbox" id="seulement"> Seulement ceux avec une valeur pour cet indicateur</label>

  <button id="reinit" type="button">Réinitialiser les filtres</button>
  <p id="compteur"></p>

  <p class="note">
    Sources : Référentiel des établissements, Parcoursup, InserSup, SISE (data.enseignementsup-recherche.gouv.fr)
    et Carte des loyers (data.gouv.fr). Les taux d'emploi et salaires sont des moyennes pondérées par le nombre de
    sortants, pas des taux officiels. Les loyers sont ceux de la commune. Les établissements sans coordonnées
    n'apparaissent pas sur la carte.
  </p>
</aside>
<div id="carte"></div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet.markercluster/1.5.3/leaflet.markercluster.min.js"></script>
<script>
const DONNEES = __DONNEES__;

const INDICATEURS = {
  taux_emploi_12m_pondere: { label: "Taux d'emploi à 12 mois", unite: " %", dec: 1 },
  salaire_median_12m_pondere: { label: "Salaire médian à 12 mois (pondéré)", unite: " €", dec: 0 },
  pression_globale: { label: "Pression Parcoursup (candidats / places)", unite: "", dec: 1 },
  taux_acces_pondere_pct: { label: "Taux d'accès Parcoursup", unite: " %", dec: 0 },
  loyer_1_2_pieces_eur_m2: { label: "Loyer 1-2 pièces de la commune", unite: " €/m²", dec: 1 },
  part_loyer_studio_dans_salaire_pct: { label: "Part du loyer d'un studio dans le salaire", unite: " %", dec: 0 },
  nb_diplomes: { label: "Diplômés délivrés (SISE)", unite: "", dec: 0 },
};
const COULEURS = ["#ffffcc", "#a1dab4", "#41b6c4", "#2c7fb8", "#253494"];
const GRIS = "#bdc3c9";

const echapper = (t) => String(t).replace(/[&<>"']/g,
  (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const normaliser = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const nombre = (v, dec = 0) => v.toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
const valeur = (v, dec = 0, unite = "") =>
  v === null || v === undefined ? '<span class="nd">non disponible</span>' : nombre(v, dec) + unite;

const entites = DONNEES.features;

// --- Carte --------------------------------------------------------------
const carte = L.map("carte").setView([46.6, 2.5], 6);
// Fonds de carte sans cle d'API, au choix dans le menu en haut a droite.
// (CARTO exige desormais une cle ; tile.openstreetmap.org bloque les pages ouvertes en double-clic.)
const fondGris = L.tileLayer(
  "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
  maxZoom: 16, attribution: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ" });
const fondOsmFr = L.tileLayer("https://{s}.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png", {
  subdomains: "abc", maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, OpenStreetMap France' });
const fondOsm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' });
fondGris.addTo(carte);
L.control.layers({ "Gris clair (Esri)": fondGris, "OpenStreetMap France": fondOsmFr,
                   "OpenStreetMap (via serveur local)": fondOsm }, null, { position: "topright" }).addTo(carte);
const groupe = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 40 });
carte.addLayer(groupe);

// --- Echelle de couleurs (quantiles sur l'ensemble des donnees) ----------
let bornes = [];
function calculerBornes(cle) {
  const vals = entites.map((f) => f.properties[cle]).filter((x) => x !== null && x !== undefined)
    .sort((a, b) => a - b);
  const b = [];
  for (let i = 1; i < COULEURS.length; i++) {
    const q = vals[Math.floor((vals.length * i) / COULEURS.length)];
    if (q !== undefined && (b.length === 0 || q > b[b.length - 1])) b.push(q);
  }
  return b;
}
function couleur(v) {
  if (v === null || v === undefined) return GRIS;
  let i = 0;
  while (i < bornes.length && v >= bornes[i]) i++;
  return COULEURS[Math.min(i, COULEURS.length - 1)];
}

// --- Fiche ---------------------------------------------------------------
function fiche(p) {
  const site = p.site_web && /^https?:\/\//i.test(p.site_web)
    ? `<br><a href="${echapper(p.site_web)}" target="_blank" rel="noopener">Site de l'établissement</a>` : "";
  const sources = [["referentiel", "Référentiel"], ["parcoursup", "Parcoursup"], ["insersup", "InserSup"],
                   ["sise", "SISE"], ["loyers", "Loyers"]];
  const badges = sources.map(([k, n]) =>
    `<span class="badge ${p.couverture[k] ? "" : "absent"}">${n}</span>`).join("");
  return `<div class="fiche">
    <h3>${echapper(p.nom || p.uai)}</h3>
    <p class="sous">${[p.type_etablissement, p.statut].filter(Boolean).map(echapper).join(" · ")}<br>
      ${[p.commune, p.region].filter(Boolean).map(echapper).join(", ")} · UAI ${echapper(p.uai)}${site}</p>
    <h4>Sélectivité (Parcoursup)</h4>
    <dl><dt>Formations</dt><dd>${valeur(p.nb_formations)}</dd>
        <dt>Pression (candidats / places)</dt><dd>${valeur(p.pression_globale, 1)}</dd>
        <dt>Taux d'accès</dt><dd>${valeur(p.taux_acces_pondere_pct, 0, " %")}</dd></dl>
    <h4>Insertion (InserSup)</h4>
    <dl><dt>Taux d'emploi à 12 mois</dt><dd>${valeur(p.taux_emploi_12m_pondere, 1, " %")}</dd>
        <dt>Salaire médian à 12 mois</dt><dd>${valeur(p.salaire_median_12m_pondere, 0, " €")}</dd></dl>
    <h4>Diplômes (SISE)</h4>
    <dl><dt>Diplômés délivrés</dt><dd>${valeur(p.nb_diplomes)}</dd></dl>
    <h4>Marché locatif de la commune</h4>
    <dl><dt>Loyer 1-2 pièces</dt><dd>${valeur(p.loyer_1_2_pieces_eur_m2, 1, " €/m²")}</dd>
        <dt>Loyer 3 pièces et +</dt><dd>${valeur(p.loyer_3_pieces_plus_eur_m2, 1, " €/m²")}</dd>
        <dt>Loyer d'un studio / salaire</dt><dd>${valeur(p.part_loyer_studio_dans_salaire_pct, 0, " %")}</dd></dl>
    <div class="badges">${badges}</div></div>`;
}

// --- Filtres et affichage -----------------------------------------------
const el = (id) => document.getElementById(id);
function remplirListe(id, titre, valeurs) {
  el(id).innerHTML = `<option value="">${titre}</option>` +
    [...new Set(valeurs.filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr"))
      .map((v) => `<option value="${echapper(v)}">${echapper(v)}</option>`).join("");
}
el("indicateur").innerHTML = Object.entries(INDICATEURS)
  .map(([k, i]) => `<option value="${k}">${echapper(i.label)}</option>`).join("");
remplirListe("region", "Toutes les régions", entites.map((f) => f.properties.region));
remplirListe("type", "Tous les types", entites.map((f) => f.properties.type_etablissement));
remplirListe("statut", "Tous les statuts", entites.map((f) => f.properties.statut));

const legende = L.control({ position: "bottomright" });
legende.onAdd = () => { const d = L.DomUtil.create("div", "legende"); d.id = "legende"; return d; };
legende.addTo(carte);

function majLegende(cle) {
  const { label, unite, dec } = INDICATEURS[cle];
  let html = `<b>${echapper(label)}</b>`;
  const limites = [null, ...bornes, null];
  for (let i = 0; i < limites.length - 1; i++) {
    const a = limites[i], b = limites[i + 1];
    const texte = a === null ? `moins de ${nombre(b, dec)}${unite}` : b === null ? `${nombre(a, dec)}${unite} et plus`
      : `${nombre(a, dec)} à ${nombre(b, dec)}${unite}`;
    html += `<div><span class="puce" style="background:${COULEURS[i]}"></span>${texte}</div>`;
  }
  html += `<div><span class="puce" style="background:${GRIS}"></span>non disponible</div>`;
  el("legende").innerHTML = html;
}

function afficher() {
  const cle = el("indicateur").value;
  bornes = calculerBornes(cle);
  majLegende(cle);
  const reg = el("region").value, typ = el("type").value, sta = el("statut").value;
  const rech = normaliser(el("recherche").value.trim());
  const seul = el("seulement").checked;

  groupe.clearLayers();
  let n = 0;
  for (const f of entites) {
    const p = f.properties;
    if (reg && p.region !== reg) continue;
    if (typ && p.type_etablissement !== typ) continue;
    if (sta && p.statut !== sta) continue;
    if (rech && !normaliser(p.nom + " " + p.commune).includes(rech)) continue;
    const v = p[cle];
    if (seul && (v === null || v === undefined)) continue;
    const [lon, lat] = f.geometry.coordinates;
    L.circleMarker([lat, lon], { radius: 7, color: "#222", weight: 1, fillColor: couleur(v), fillOpacity: 0.92 })
      .bindTooltip(echapper(p.nom || p.uai))
      .bindPopup(() => fiche(p), { maxWidth: 320 })
      .addTo(groupe);
    n++;
  }
  el("compteur").textContent = `${n} établissement${n > 1 ? "s" : ""} affiché${n > 1 ? "s" : ""} sur ${entites.length}`;
}

["indicateur", "region", "type", "statut", "seulement"].forEach((id) => el(id).addEventListener("change", afficher));
el("recherche").addEventListener("input", afficher);
el("reinit").addEventListener("click", () => {
  ["region", "type", "statut", "recherche"].forEach((id) => (el(id).value = ""));
  el("seulement").checked = false;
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
