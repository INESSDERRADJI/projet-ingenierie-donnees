"""
04_carte.py : etape 4 du pipeline.
Genere carte.html (carte interactive) a partir du GeoJSON des etablissements.
"""

import json
from pathlib import Path

dossier = Path(__file__).resolve().parents[1] / "output"

with open(dossier / "etablissements_2022.geojson", encoding="utf-8") as f:
    geojson = json.load(f)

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
  /* couleurs : voir typesCouleur dans le script */
  .marker-cluster-small, .marker-cluster-medium, .marker-cluster-large { background-color: rgba(107,119,133,.35); }
  .marker-cluster-small div, .marker-cluster-medium div, .marker-cluster-large div
    { background-color: rgba(75,85,99,.85); color: #fff; font-weight: 600; }
  .fiche h3 { margin: 0 0 2px; font-size: 14.5px; }
  .fiche .sous { margin: 0 0 8px; }
  .fiche h4 { margin: 10px 0 3px; font-size: 11px; text-transform: uppercase; letter-spacing: .04em; color: var(--discret); }
  .fiche dl { margin: 0; display: grid; grid-template-columns: 1fr auto; gap: 2px 12px; font-size: 12.5px; }
  .fiche dt { color: var(--discret); }
  .fiche dd { margin: 0; text-align: right; font-weight: 600; }
  .niveau { display: block; font-size: 11.5px; color: var(--discret); }
  .fiche details { font-size: 12px; margin-top: 6px; color: var(--discret); }
  .fiche summary { cursor: pointer; }
  .fiche details dl { margin-top: 5px; }
  .nd { color: #9aa5b1; font-weight: 400; font-style: italic; }
  @media (max-width: 900px) {
    body { height: auto; min-height: 100%; grid-template-columns: 1fr; grid-template-rows: auto minmax(320px, 55vh) auto; }
    aside { border-right: 0; border-bottom: 1px solid var(--trait); }
    #details-etablissement { border-left: 0; border-top: 1px solid var(--trait); max-height: 55vh; }
  }
</style>
</head>
<body>
<aside>
  <h1>Liens entre sélectivité académique, insertion professionnelle et marché immobilier local pour les établissements de l'enseignement supérieur</h1>

  <label for="recherche">Établissement, UAI ou commune</label>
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
  <select id="sans-point" aria-label="Établissements sans coordonnées"></select>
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
const fiches = [...entites.map(f => f.properties), ...DONNEES.sans_point];
const parUai = new Map(fiches.map(p => [p.uai, p]));
// Les deux parcours de consultation partagent le même objet formation.
const origineFormation = new Map();
const composantes = new Map();
for (const p of fiches) {
  for (const f of p.formations) {
    origineFormation.set(f, p);
    if (!f.uai_institution) continue;
    if (!composantes.has(f.uai_institution)) composantes.set(f.uai_institution, []);
    composantes.get(f.uai_institution).push(f);
  }
}
const regionCanonique = r => ({"Ile-de-France": "Île-de-France", "Etranger": "Étranger",
  "Provence-Alpes-Côte d’Azur": "Provence-Alpes-Côte d'Azur"})[r] || r;

// --- Carte --------------------------------------------------------------
const carte = L.map("carte", {
  minZoom: 2,
  maxBounds: [[-85.0511, -180], [85.0511, 180]],
  maxBoundsViscosity: 1,
}).setView([46.6, 2.5], 6);
// deux fonds de carte sans cle d'API (menu en haut a droite)
const fondGris = L.tileLayer(
  "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
  noWrap: true, maxZoom: 16, attribution: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ" });
const fondOsmFr = L.tileLayer("https://{s}.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png", {
  noWrap: true, subdomains: "abc", maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, OpenStreetMap France' });
fondGris.addTo(carte);
L.control.layers({ "Gris clair (Esri)": fondGris, "OpenStreetMap France": fondOsmFr }, null, { position: "topright" }).addTo(carte);
const groupe = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 40 });
carte.addLayer(groupe);

// --- Panneau de détails --------------------------------------------------
let etablissementSelectionne = null;
let formationSelectionnee = null;

function lignesHtml(lignes) {
  return '<dl>' + lignes.map(([libelle, mesure, dec, unite]) =>
    `<dt>${libelle}</dt><dd>${valeur(mesure, dec, unite)}</dd>`).join("") + '</dl>';
}

function section(titre, source, lignes, suite = "") {
  const contenu = lignes.length ? lignesHtml(lignes) : '<span class="nd">Non disponible</span>';
  return `<section><h3>${titre}</h3><p class="sous">${echapper(source)}</p>${contenu}${suite}</section>`;
}

function insertionDiplomes(p, f = {}) {
  const institution = parUai.get(f.uai_institution);
  function indicateur(libelle, cle, dec, unite) {
    const discipline = f[cle === "nb_diplomes" ? "nb_diplomes_discipline" : cle];
    const mesure = discipline ?? p[cle] ?? institution?.[cle] ?? null;
    const niveau = discipline != null ? "Discipline · " + (f.discipline || f.code_secteur_disciplinaire)
      : p[cle] != null ? "Établissement entier" + (f.uai_institution ? " · " + p.nom : "")
      : mesure != null ? "Institution de rattachement · " + institution.nom : "";
    return {libelle, mesure, dec, unite, niveau};
  }
  function rubrique(titre, source, indicateurs) {
    const niveaux = new Set(indicateurs.map(i => i.niveau).filter(Boolean));
    if (niveaux.size === 1) source += " · " + [...niveaux][0];
    return section(titre, source, indicateurs.map(({libelle, mesure, dec, unite, niveau}) => {
      const origine = niveaux.size > 1 && niveau ? '<small class="niveau">' + echapper(niveau) + '</small>' : "";
      return [libelle + origine, mesure, dec, unite];
    }));
  }
  const emploi = [
    indicateur("Emploi salarié en France", "taux_emploi_12m_pondere", 1, " %"),
    indicateur("Part stable parmi les salariés", "taux_emploi_stable_12m_pondere", 1, " %"),
    indicateur("Salaire net mensuel", "salaire_median_12m_pondere", 0, " €"),
  ];
  const diplomes = [indicateur("Total", "nb_diplomes")];
  const note = [...emploi, ...diplomes].some(i => i.niveau.startsWith("Institution"))
    ? '<p class="sous">Les chiffres de l’institution couvrent son ensemble. Ils ne mesurent ni la formation ni la composante.</p>' : "";
  return note + rubrique("Insertion professionnelle", "InserSup 2022 · à 12 mois", emploi)
    + rubrique("Diplômes délivrés", "SISE 2021–2022", diplomes);
}

function selectivite(p, f) {
  if (!f) return section("Sélectivité académique", "Parcoursup 2022 · " +
    (p.formations.length ? "formations directes" : "aucune formation directe"), p.formations.length ? [
      ["Candidatures par place", p.pression_globale, 2],
      ["Taux d’accès", p.taux_acces_pondere_pct, 1, " %"],
    ] : []);
  const comparaison = [
    ["Candidatures par place", p.pression_globale, 2, "", f.pression],
    ["Taux d’accès", p.taux_acces_pondere_pct, 1, " %", f.taux_acces_pct],
  ].filter(([, v, , , formation]) => v != null && v !== formation);
  const complement = comparaison.length
    ? '<details><summary>Comparer avec l’établissement</summary>' + lignesHtml(comparaison) + '</details>' : "";
  const source = ["Parcoursup 2022", f.selectivite || "Formation", f.commune !== p.commune && f.commune].filter(Boolean).join(" · ");
  return section("Sélectivité académique", source, [
    ["Taux d’accès", f.taux_acces_pct, 1, " %"],
    ["Places", f.capacite],
    ["Candidatures", f.nb_candidats],
    ["Candidatures par place", f.pression, 2],
    ["Propositions", f.nb_propositions],
  ], complement);
}

function marcheLocatif(p, f = {}) {
  const m = p.loyers_commune_declaree || p;
  const origine = p.loyers_commune_declaree ? "Commune déclarée, GPS non confirmé"
    : p.origine_code_commune === "inference_cog_2022" ? "Commune vérifiée par GPS"
    : p.origine_code_commune === "sise" ? "Commune SISE" : p.origine_code_commune ? "Commune du référentiel" : "Commune non vérifiée";
  const lignes = [
    ["Studio de 30 m² estimé", m.loyer_studio_30m2_estime_eur, 0, " €/mois"],
    ["1 à 2 pièces", m.loyer_1_2_pieces_eur_m2, 2, " €/m²"],
    ["3 pièces et plus", m.loyer_3_pieces_plus_eur_m2, 2, " €/m²"],
  ];
  if (f.part_loyer_salaire_discipline_pct != null)
    lignes.push(["Loyer / salaire de la discipline", f.part_loyer_salaire_discipline_pct, 1, " %"]);
  return section("Marché locatif", ["Carte des loyers 2022", origine, m.nom_commune || p.commune].filter(Boolean).join(" · "),
    lignes.some(([, v]) => v != null) ? lignes : []);
}

function afficherIndicateurs() {
  const {p, resultats} = etablissementSelectionne;
  const f = resultats.find(formation => formation.code_formation === formationSelectionnee);
  const origine = origineFormation.get(f) || p;
  const institution = parUai.get(f?.uai_institution);
  const site = f ? [origine.nom, f.commune, f.uai_source].filter(Boolean).join(" · ") : "";
  const provenance = f ? '<p class="sous">' + (origine === p ? "Formation directe" : "Composante") +
    " · " + echapper(site) + '</p>' : "";
  const lien = institution && institution !== p
    ? '<details><summary>Institution de rattachement · ' + echapper(institution.nom) +
      '</summary><p class="sous">Vue de l’institution entière · ' + echapper(institution.uai) +
      '</p>' + selectivite(institution) + insertionDiplomes(institution) + marcheLocatif(institution) + '</details>' : "";
  el("indicateurs-formation").innerHTML = provenance + selectivite(origine, f) +
    insertionDiplomes(origine, f) + marcheLocatif(origine, f) + lien;
}

function afficherDetails() {
  const panneau = el("details-etablissement");
  if (!etablissementSelectionne) {
    panneau.innerHTML = '<p class="sous">Sélectionnez un établissement sur la carte.</p>';
    return;
  }
  const { p, resultats } = etablissementSelectionne;
  const lieu = [p.commune, p.region].filter(Boolean).map(echapper).join(", ");
  const type = [p.type_etablissement, p.statut || p.statut_parcoursup].filter(Boolean).map(echapper).join(" · ");
  const groupes = new Map();
  for (const f of resultats) {
    const origine = origineFormation.get(f);
    if (!groupes.has(origine)) groupes.set(origine, []);
    groupes.get(origine).push(f);
  }
  const directes = groupes.get(p)?.length || 0;
  const reliees = resultats.length - directes;
  const options = [...groupes].map(([origine, formations]) => {
    const titre = (origine === p ? "Directes" : "Composante") + " · " + origine.nom;
    const choix = formations.map(f => {
      const libelle = f.specialite && f.specialite !== f.filiere
        ? `${f.filiere} · ${f.specialite}` : f.filiere;
      return `<option value="${echapper(f.code_formation)}">${echapper(libelle)}</option>`;
    }).join("");
    return `<optgroup label="${echapper(titre)}">${choix}</optgroup>`;
  }).join("");
  const bilan = reliees ? `${directes} en direct · ${reliees} via les composantes` : resultats.length;
  panneau.innerHTML = `
    <h2>${echapper(p.nom || p.uai)}</h2>
    <p class="sous">${type ? type + "<br>" : ""}${lieu ? lieu + " · " : ""}UAI ${echapper(p.uai)}</p>
    ${resultats.length ? `
      <label for="formation-selection">Formations (${bilan})</label>
      <select id="formation-selection">${composantes.has(p.uai) ? '<option value="">Vue de l’établissement</option>' : ""}${options}</select>
      <div id="indicateurs-formation"></div>`
      : selectivite(p) + insertionDiplomes(p) + marcheLocatif(p)}
`;
  if (!resultats.length) {
    formationSelectionnee = null;
    return;
  }
  if (!resultats.some((f) => f.code_formation === formationSelectionnee)) {
    const filtre = el("type-formation").value || el("recherche-formation").value.trim();
    formationSelectionnee = composantes.has(p.uai) && !filtre ? "" : resultats[0].code_formation;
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
remplirListe("region", "Toutes les régions", fiches.map(p => regionCanonique(p.region)));
remplirListe("type", "Tous les types", fiches.map(p => p.type_etablissement));

remplirListe("type-formation", "Tous les types de formation",
  entites.flatMap((f) => f.properties.formations.map((formation) => formation.type_formation)));

const typesCouleur = [
  ["Licence", "#2563eb", "licence"],
  ["Double licence", "#60a5fa", "double licence"],
  ["BUT", "#059669", "but"],
  ["BTS", "#ea580c", "bts"],
  ["CPGE", "#eab308", "cpge"],
  ["Ingénieur", "#7c3aed", "formation d'ingenieur"],
  ["École de commerce", "#db2777", "formation des ecoles de commerce"],
  ["Infirmier", "#dc2626", "d.e infirmier"],
  ["DN MADE", "#0891b2", "dn made"],
  ["Mention complémentaire", "#84cc16", "mention complementaire"],
  ["Autres types", "#9ca3af", ""],
  ["Plusieurs types", "#1f2937", ""],
];
const couleurs = Object.fromEntries(typesCouleur.map(([nom, c]) => [nom, c]));
const icones = new Map(typesCouleur.map(([nom, c]) => [
  nom, L.divIcon({ className: "", html: `<span class="point-etablissement" style="--couleur:${c}; display:block; width:14px; height:14px"></span>`, iconSize: [14, 14] }),
]));
el("legende").innerHTML = typesCouleur.map(([nom, c]) =>
  `<li><span class="point-etablissement" style="--couleur:${c}" aria-hidden="true"></span>${nom}</li>`).join("");

function categorie(type) {
  const t = typesCouleur.find(([, , debut]) => debut && type.startsWith(debut));
  return t ? t[0] : "Autres types";
}
function couleurFormations(formations) {
  const cats = new Set(formations.map((f) => normaliser(f.type_formation)).filter(Boolean).map(categorie));
  if (cats.size > 1) return "Plusieurs types";
  return cats.size ? [...cats][0] : "Autres types";
}

const index = [...entites, ...DONNEES.sans_point.map(properties => ({properties}))].map((f) => {
  const p = f.properties;
  const [lon, lat] = f.geometry?.coordinates || [];
  const marqueur = f.geometry && L.marker([lat, lon], {
    icon: icones.get("autres"),
  }).bindTooltip(echapper(p.nom || p.uai));
  const entree = {
    p,
    marqueur,
    recherche: normaliser([p.nom, p.commune, p.uai, ...p.formations.map(f => f.uai_source)].filter(Boolean).join(" ")),
    formations: [...p.formations, ...(composantes.get(p.uai) || [])].map((formation) => ({
      formation,
      recherche: normaliser([formation.type_formation, formation.filiere, formation.specialite,
        formation.code_formation, formation.commune, origineFormation.get(formation).nom]
        .filter(Boolean).join(" ")),
    })),
    resultats: [],
    couleur: "autres",
  };
  marqueur?.on("click", () => {
    el("sans-point").value = "";
    if (etablissementSelectionne !== entree) formationSelectionnee = null;
    etablissementSelectionne = entree;
    el("details-etablissement").scrollTop = 0;
    afficherDetails();
  });
  return entree;
});

el("sans-point").addEventListener("change", () => {
  etablissementSelectionne = index.find(e => e.p.uai === el("sans-point").value) || null;
  formationSelectionnee = null;
  afficherDetails();
});

function afficher() {
  const region = el("region").value;
  const type = el("type").value;
  const typeFormation = el("type-formation").value;
  const recherche = normaliser(el("recherche").value.trim());
  const mots = normaliser(el("recherche-formation").value.trim()).split(/\s+/).filter(Boolean);
  const filtreFormation = typeFormation || mots.length;

  const marqueurs = [];
  const sansPoint = [];
  for (const entree of index) {
    const { p } = entree;
    if (region && regionCanonique(p.region) !== region) continue;
    if (type && p.type_etablissement !== type) continue;
    if (recherche && !entree.recherche.includes(recherche)) continue;

    entree.resultats = entree.formations
      .filter(({ formation, recherche }) =>
        (!typeFormation || formation.type_formation === typeFormation)
        && mots.every((mot) => recherche.includes(mot)))
      .map(({ formation }) => formation);

    if (filtreFormation && !entree.resultats.length) continue;
    if (!entree.marqueur) {
      sansPoint.push(entree);
      continue;
    }
    const couleur = couleurFormations(entree.resultats);
    if (couleur !== entree.couleur) {
      entree.marqueur.setIcon(icones.get(couleur));
      entree.couleur = couleur;
    }
    marqueurs.push(entree.marqueur);
  }

  groupe.clearLayers();
  groupe.addLayers(marqueurs);
  const liste = el("sans-point");
  liste.hidden = !sansPoint.length;
  liste.innerHTML = '<option value="">' + sansPoint.length + ' sans coordonnées</option>' +
    sansPoint.map(({p}) => '<option value="' + echapper(p.uai) + '">' + echapper(p.nom + " · " + p.uai) + '</option>').join("");
  if (etablissementSelectionne) {
    if (!marqueurs.includes(etablissementSelectionne.marqueur) && !sansPoint.includes(etablissementSelectionne)) {
      etablissementSelectionne = null;
      formationSelectionnee = null;
    }
    if (sansPoint.includes(etablissementSelectionne)) liste.value = etablissementSelectionne.p.uai;
    afficherDetails();
  }
  const n = marqueurs.length;
  el("compteur").textContent = `${n.toLocaleString("fr-FR")} établissement${n > 1 ? "s" : ""} sur la carte`;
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
