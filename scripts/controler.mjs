// Dernière vérification avant d'enregistrer : en cas d'anomalie, la collecte échoue et les fichiers en ligne ne changent pas.
import { existsSync, readdirSync } from 'node:fs'
import { lireJson } from './outils.mjs'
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
}
if (erreurs.length) { console.log(`@ ECHEC ${erreurs.length} anomalies\n` + erreurs.slice(0, 30).join('\n')); process.exit(1) }
console.log('@ Contrôle bon')
