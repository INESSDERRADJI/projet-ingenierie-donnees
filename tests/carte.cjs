// Exécuter avec node tests/carte.cjs. Seuls le DOM et Leaflet sont simulés.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const lire = nom => fs.readFileSync(path.join(__dirname, "../output", nom), "utf8");
const html = lire("carte.html");
const script = html.split("<script>").pop().split("</script>")[0];
const elements = new Map();
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, {
      value: "", addEventListener(type, cb) { this[type] = cb; }
    });
    return elements.get(id);
  }
};
const couche = () => ({addTo() {}, setView() {return this;}, addLayer() {},
  bindTooltip() {return this;}, on(type, cb) {this[type] = cb;}, setIcon() {},
  clearLayers() {}, addLayers(points) {this.points = points;}});
const L = {map: couche, marker: couche, tileLayer: couche, control: {layers: couche},
  markerClusterGroup: couche, divIcon: couche};
const api = new Function("document", "L", script +
  "\nreturn {DONNEES, index, parUai, el, afficher, groupe, insertionDiplomes, nombre, echapper};")(document, L);
const {index, parUai, el, afficher, groupe, insertionDiplomes, nombre} = api;
assert.deepEqual(api.DONNEES, JSON.parse(lire("etablissements_2022.geojson")));
const cles = ["taux_emploi_12m_pondere", "taux_emploi_stable_12m_pondere",
  "salaire_median_12m_pondere", "nb_diplomes"];
const bilan = cles.map(() => [0, 0, 0, 0]);
let formations = 0;
const attendues = new Map(), rendus = new Map(), origines = new Set();
const principal = () => el("indicateurs-formation").innerHTML;
function choisir(code) {
  el("formation-selection").value = code;
  el("formation-selection").change();
  return principal();
}
for (const {p, marqueur} of index) {
  if (marqueur) marqueur.click();
  else {
    el("sans-point").value = p.uai;
    el("sans-point").change();
  }
  const panneau = el("details-etablissement").innerHTML +
    (el("details-etablissement").innerHTML.includes('id="formation-selection"') ? principal() : "");
  assert(panneau.includes(p.uai));
  const loyer = (p.loyers_commune_declaree || p).loyer_1_2_pieces_eur_m2;
  if (!p.formations.length && loyer != null) assert(panneau.includes(nombre(loyer, 2) + " €/m²"));
  if (!p.formations.length) assert(panneau.includes(insertionDiplomes(p)));
  for (const f of p.formations) {
    formations++;
    const rendu = choisir(f.code_formation);
    if (f.uai_institution) {
      if (!attendues.has(f.uai_institution)) attendues.set(f.uai_institution, []);
      attendues.get(f.uai_institution).push(f.code_formation);
      origines.add(p.uai);
      assert(rendu.includes("Rattaché à : " + parUai.get(f.uai_institution).nom.replaceAll("&", "&amp;").replaceAll("'", "&#39;")));
      rendus.set(f.code_formation, rendu.replace("Formation directe ·", "Composante ·"));
    }
    if (loyer != null) assert(rendu.includes(nombre(loyer, 2) + " €/m²"));
    assert.equal(rendu.split("<h3>").length, 5);
    const sections = rendu.split("<section>").slice(1);
    assert.equal(sections[3].includes('class="verifie"'), !p.loyers_commune_declaree && p.origine_code_commune === "inference_cog_2022");
    const lignes = sections.slice(1, 3).flatMap(s => s.split("<dt>").slice(1));
    assert(!rendu.includes("<details>") && !rendu.includes("Les chiffres de l’institution"));
    assert(sections[1].includes("Salaire net mensuel indicatif"));
    assert(sections[2].includes("Nombre de diplômes"));
    const niveaux = new Set(cles.slice(0, 3).map(k => f[k] != null ? 0 : p[k] != null ? 1 :
      parUai.get(f.uai_institution)?.[k] != null ? 2 : null).filter(v => v != null));
    assert.equal(sections[1].includes('class="niveau"'), niveaux.size > 1);
    cles.forEach((cle, i) => {
      const valeurs = [f[i === 3 ? "nb_diplomes_discipline" : cle], p[cle],
        parUai.get(f.uai_institution)?.[cle]];
      const niveau = valeurs.findIndex(v => v != null);
      bilan[i][niveau < 0 ? 3 : niveau]++;
      const ligne = lignes[i].split("</dd>")[0];
      if (niveau < 0) assert(ligne.includes("Non disponible"));
      else {
        const origine = sections[i === 3 ? 2 : 1].split("<dl>")[0] + ligne;
        const libelle = niveau === 2 ? "Données globales de " + api.echapper(parUai.get(f.uai_institution).nom)
          : niveau === 1 ? "Établissement entier" : "Discipline ·";
        assert(origine.includes(niveau === 0 ? libelle : '<span class="global">' + libelle));
        assert(ligne.includes("<dd>" + nombre(valeurs[niveau], i < 2 ? 1 : 0)));
      }
    });
  }
}
assert.equal(formations, 13644);
const evry = parUai.get("0912417H");
assert.equal(evry.loyers_commune_declaree.code_commune, "91228");
assert.equal(evry.loyers_commune_declaree.loyer_studio_30m2_estime_eur, 544);
for (const f of evry.formations) {
  const fiche = rendus.get(f.code_formation);
  assert(fiche.includes("Commune déclarée, GPS non confirmé"));
  assert(fiche.includes("Évry-Courcouronnes"));
  assert(fiche.includes("18,12 €/m²"));
}
assert.equal(index.length, 4071);
assert.equal(attendues.size, 95);
assert.equal(origines.size, 409);
assert.equal(rendus.size, 2046);
assert.equal(attendues.get("0912408Y").length, 51);
for (const [uai, codes] of attendues) {
  const entree = index.find(e => e.p.uai === uai);
  entree.marqueur.click();
  const panneau = el("details-etablissement").innerHTML;
  const options = [...panneau.matchAll(/<option value="([^"]+)">/g)].map(m => m[1]);
  const directs = entree.p.formations.map(f => f.code_formation);
  assert.deepEqual(options.sort(), [...directs, ...codes].sort());
  assert.equal(new Set(options).size, options.length);
  const vue = choisir("");
  assert(vue.includes(insertionDiplomes(entree.p)));
  assert.equal(vue.includes("Sélectionnez une formation pour consulter sa sélectivité"), directs.length === 0);
  for (const code of codes) assert.equal(choisir(code), rendus.get(code), code);
}
el("recherche").value = "0912408Y";
el("recherche-formation").value = "BUT informatique Orsay";
afficher();
assert.equal(groupe.points.length, 1);
groupe.points[0].click();
assert.equal(el("formation-selection").value, "10902");
assert(principal().includes("0910923J"));
el("reinit").click();
assert(insertionDiplomes({nb_diplomes: 4}, {nb_diplomes_discipline: 0}).includes("<dd>0</dd>"));
el("recherche").value = "0911986P";
afficher();
assert.equal(groupe.points.length, 1);
groupe.points[0].click();
assert(principal().includes("Rattaché à : Université Paris-Saclay"));
el("type-formation").value = "BTS";
afficher();
assert.equal(groupe.points.length, 0);
assert(!el("details-etablissement").innerHTML.includes("0911986P"));
el("reinit").click();
assert.equal(groupe.points.length, api.DONNEES.features.length);
el("region").value = "Île-de-France";
afficher();
assert.equal(groupe.points.length, index.filter(e => e.marqueur &&
  ["Ile-de-France", "Île-de-France"].includes(e.p.region)).length);
console.log(index.length, "fiches,", formations, "formations. Discipline, établissement, institution, absence", bilan);
