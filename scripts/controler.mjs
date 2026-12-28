// Dernière vérification avant d'enregistrer : en cas d'anomalie, la collecte échoue et les fichiers en ligne ne changent pas.
import { existsSync, readdirSync } from 'node:fs'
import { ecrireJson, lireJson } from './outils.mjs'
const erreurs = [], quoi = process.argv.slice(2), voir = (n) => quoi.includes(n) || !quoi.length
const verifier = (ok, m) => { if (!ok) erreurs.push(m) }
const { communes } = lireJson('v1/index.json'), codes = communes.map((c) => c[0])
verifier(codes.length > 600 && new Set(codes).size === codes.length, `liste des communes : ${codes.length}`)
for (const [code, nom, cp, lon, lat] of communes) verifier(/^\d[\dAB]\d{3}$/.test(code) && nom && /^\d{5}/.test(cp) && lon > -6 && lon < 10 && lat > 41 && lat < 52, `index ${code} ${nom}`)
if (voir('fiches')) {
  let contact = 0
  for (const c of codes) { const f = lireJson(`v1/c/${c}.json`); contact += !!(f.tel || f.email); verifier(Array.isArray(f.hameaux) && f.contenus?.rubriques && f.urbanisme?.docs, `fiche ${c}`); for (const r of Object.values(f.contenus.rubriques)) for (const l of [...r.liens, ...r.docs]) verifier(/^https?:\/\//.test(l.url), `lien ${c} ${l.url}`) }
  console.log('@ Contact connu', contact, '/', codes.length); verifier(contact > codes.length * 0.9, 'trop de mairies sans contact')
}
if (voir('cadastre')) {
  let sans = 0, dossiers = 0
  for (const c of codes) {
    if (!existsSync(`v1/cadastre/${c}.json`)) { sans++; continue }
    const f = lireJson(`v1/cadastre/${c}.json`)
    verifier(f.voies.every(([, l]) => l.every(([, ids]) => ids.every((i) => f.surfaces[i] >= 0))), `cadastre ${c} : surface manquante`)
    if (existsSync(`v1/permis/${c}.json`)) for (const p of lireJson(`v1/permis/${c}.json`).permis) { dossiers++; verifier(['PC', 'DP', 'PA', 'PD'].includes(p.t) && Object.keys(p).every((k) => 'ntedoapxv'.includes(k)), `permis ${c} ${p.n}`) }
  }
  console.log('@ Sans cadastre', sans, '; dossiers', dossiers); verifier(sans < codes.length * 0.03, 'trop de cadastres manquants')
}
if (voir('infos')) {
  let e = 0, a = 0
  for (const f of readdirSync('v1/evenements')) for (const x of lireJson('v1/evenements/' + f).evenements) { e++; verifier(/^\d{4}-\d\d-\d\d$/.test(x.d) && x.t && (x.u === '' || /^https?:\/\//.test(x.u ?? '')), `événement ${f} ${x.t}`) }
  for (const c of codes) if (existsSync(`v1/actus/${c}.json`)) for (const x of lireJson(`v1/actus/${c}.json`).actus) { a++; verifier(/^https?:\/\//.test(x.u) && x.t, `actu ${c} ${x.t}`) }
  console.log('@ Événements', e, 'actualités', a); verifier(e > 100 && a > 300, 'lecture trop pauvre')
  const ids = new Set(); let n = 0
  for (const f of readdirSync('v1/commerces')) for (const x of lireJson('v1/commerces/' + f).commerces) { n++; ids.add(x.i); verifier(x.n && x.k && x.g && x.p?.length === 2 && (!x.u || /^https?:\/\//.test(x.u)), `commerce ${f} ${x.i}`) }
  console.log('@ Commerces', n); verifier(n > 12000 && ids.size === n, `commerces : ${n}, ${n - ids.size} en double`)
  for (const x of lireJson('sources/ajouts.json').commerces) if (!ids.has(x.i)) console.log('@ Ajout absent', x.i)
}
if (voir('collectes')) {
  let avec = 0, liens = 0
  const jour = new Date().toISOString().slice(0, 10), hier = existsSync('sources/collectes.json') ? lireJson('sources/collectes.json').avec : 0
  for (const c of codes) {
    if (!existsSync(`v1/collectes/${c}.json`)) continue
    const f = lireJson(`v1/collectes/${c}.json`)
    verifier(f.source?.n && /^https?:\/\//.test(f.source.u), `ramassage ${c} : source`)
    if (!f.collectes.length) { liens++; continue }
    avec++
    verifier(new Set(f.collectes.map((x) => x.id)).size === f.collectes.length, `ramassage ${c} : identifiants`)
    for (const x of f.collectes) {
      verifier(['ordures', 'jaune', 'verre', 'vegetaux', 'encombrants'].includes(x.type) && [0, 7, 14, 42].includes(x.intervalle) && /^\d{4}-\d\d-\d\d$/.test(x.debut) && (x.secteur === '' ? !f.secteurs.length : f.secteurs.includes(x.secteur)), `ramassage ${c} ${x.type} ${x.secteur} ${x.intervalle}`)
      verifier(x.dates.every((d, i) => /^\d{4}-\d\d-\d\d$/.test(d) && (!i || d > x.dates[i - 1])) && (!x.intervalle || !x.dates.length || x.debut > x.dates.at(-1)), `ramassage ${c} ${x.type} : dates en désordre`)
      if (x.type === 'ordures' && x.confirmeJusque > new Date(Date.now() + 15 * 864e5).toISOString().slice(0, 10)) verifier(x.dates.length > 0, `ramassage ${c} : aucune date à venir`)
    }
  }
  console.log('@ Ramassages', avec, 'calendriers,', liens, 'liens'); verifier(avec > 200 && avec >= hier * 0.85, `trop peu de calendriers : ${avec} contre ${hier}`)
  if (!erreurs.length) ecrireJson('sources/collectes.json', { date: jour, avec })
}
if (erreurs.length) { console.log(`@ ECHEC ${erreurs.length} anomalies\n` + erreurs.slice(0, 30).join('\n')); process.exit(1) }
console.log('@ Contrôle bon')
