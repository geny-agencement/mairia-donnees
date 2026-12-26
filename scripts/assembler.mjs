// Réunit les sources : v1/index.json (toutes les communes, léger) et v1/c/<code>.json (la fiche complète d'une commune).
import { existsSync, mkdirSync, rmSync, readdirSync } from 'node:fs'
import { communesDe, ecrireJson, lireJson } from './outils.mjs'
const communes = communesDe(), lire = (f) => (existsSync(f) ? lireJson(f) : { date: '', communes: {} })
const rub = lire('sources/rubriques.json'), urba = lire('sources/urbanisme.json')
mkdirSync('v1/c', { recursive: true })
const codes = new Set(communes.map((c) => c.code + '.json'))
for (const f of readdirSync('v1/c')) if (!codes.has(f)) rmSync('v1/c/' + f)
ecrireJson('v1/index.json', { date: lireJson('sources/communes.json').date, communes: communes.map((c) => [c.code, c.nom, c.codesPostaux.join(' '), c.lon, c.lat]) })
for (const c of communes) {
  const { codesPostaux, lon, lat, code, nom, ...x } = c
  ecrireJson(`v1/c/${code}.json`, { ...x, contenus: { date: rub.date, ...(rub.communes[code] ?? { rubriques: {} }) }, urbanisme: urba.communes[code] ?? { rnu: false, docs: [] } })
}
console.log('@ Assemblé', communes.length, 'communes ; avec rubriques', Object.values(rub.communes).filter((x) => Object.keys(x.rubriques).length).length, '; avec document', Object.values(urba.communes).filter((x) => x.docs.length).length)
