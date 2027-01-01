// Fabrique v1/poste.json : bureaux de poste, agences communales et relais, avec leurs horaires.
// Source : La Poste, données ouvertes (ODbL), jeux « laposte-poincont2 » et « laposte-ouvertur ».
import { existsSync } from 'node:fs'
import { DEPARTEMENTS, communesDe, ecrireJson, km, lireJson } from './outils.mjs'

const BASE = 'https://data.laposte.fr/data-fair/api/v1/datasets/', VOISINS = { 27: ['14', '60', '61', '76', '95'], 29: ['22', '56'], 77: ['02', '10', '45', '51', '60', '89', '91', '93', '94', '95'], 78: ['27', '91', '92', '95'], 28: ['27', '41', '45', '61', '72', '91'] }
const pause = (ms) => new Promise((r) => setTimeout(r, ms))
async function lire(url) {
  for (let i = 1; ; i++) {
    await pause(800)
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(90000), headers: { 'user-agent': 'mairia-donnees (+https://github.com/geny-agencement/mairia-donnees)' } })
      if (!r.ok) throw new Error(`${r.status} ${(await r.text()).slice(0, 200)}`)
      return await r.json()
    } catch (e) { if (i >= 4) throw new Error(`${url.slice(0, 200)} : ${e.message}`); await pause(i * 5000) }
  }
}
async function lignes(jeu, qs, select) {
  const l = []
  let url = `${BASE}${jeu}/lines?${new URLSearchParams({ qs, select, size: '5000' })}`
  while (url) { const x = await lire(url); l.push(...x.results); url = x.results.length && l.length < x.total ? x.next : null }
  return l
}

/* 1. Points de contact : ceux des départements suivis, et ceux des voisins à moins de 8 km d'une de nos communes. */
const communes = communesDe(), deps = [...new Set([...DEPARTEMENTS, ...DEPARTEMENTS.flatMap((d) => VOISINS[d] ?? [])])]
const bruts = []
for (const d of deps) bruts.push(...(await lignes('laposte-poincont2', `code_insee:${d}*`, 'identifiant_a,libelle_du_site,caracteristique_du_site,adresse,complement_d_adresse,lieu_dit,code_postal,localite,latitude,longitude,code_insee').catch(async (e) => { if (!/400/.test(e.message)) throw e; return lignes('laposte-poincont2', `code_insee:${d}*`, 'identifiant_a,libelle_du_site,caracteristique_du_site,adresse,code_postal,localite,latitude,longitude,code_insee') })))
const PETITS = new Set(['de', 'du', 'des', 'la', 'le', 'les', 'et', 'sur', 'sous', 'en', 'au', 'aux', 'à', 'd', 'l'])
const beau = (s) => String(s ?? '').trim().toLowerCase().replace(/\s+/g, ' ').replace(/[\p{L}]+/gu, (m, i) => (i && PETITS.has(m) ? m : m[0].toUpperCase() + m.slice(1)))
const nomsCommunes = new Map(communes.map((c) => [c.code, c.nom]))
const points = bruts.filter((x) => x.latitude && x.longitude && x.identifiant_a && !/ferm/i.test(x.caracteristique_du_site ?? '')).map((x) => {
  const g = /bureau/i.test(x.caracteristique_du_site) ? 'bureau' : /relais|partenaire/i.test(x.caracteristique_du_site) ? 'relais' : 'agence'
  return { i: x.identifiant_a, g, n: beau(String(x.libelle_du_site).replace(/\s+(AP|RP|BP|LPP|LPR)$/i, '')), a: beau(x.adresse), v: nomsCommunes.get(x.code_insee) ?? beau(x.localite), c: x.code_insee, p: [Math.round(x.longitude * 1e5) / 1e5, Math.round(x.latitude * 1e5) / 1e5] }
}).filter((x) => DEPARTEMENTS.some((d) => x.c.startsWith(d)) || communes.some((c) => km(c, { lon: x.p[0], lat: x.p[1] }) < 8))
console.log('@ Points', points.length, JSON.stringify(points.reduce((o, x) => ({ ...o, [x.g]: (o[x.g] ?? 0) + 1 }), {})), 'types lus', [...new Set(bruts.map((x) => x.caracteristique_du_site))].join(' | '))

/* 2. Horaires jour par jour : une semaine type, et les dates qui s'en écartent. */
const jour = new Date().toISOString().slice(0, 10), limite = new Date(Date.now() + 35 * 864e5).toISOString().slice(0, 10)
const parPoint = new Map()
for (let k = 0; k < points.length; k += 40) {
  const ids = points.slice(k, k + 40).map((x) => `"${x.i}"`).join(' OR ')
  for (const x of await lignes('laposte-ouvertur', `identifiant:(${ids})`, 'identifiant,date_calendrier,plage_horaire_1,plage_horaire_2')) {
    const d = String(x.date_calendrier).slice(0, 10)
    if (d < jour) continue
    const l = [x.plage_horaire_1, x.plage_horaire_2].filter((h) => /^\d\d:\d\d-\d\d:\d\d$/.test(h ?? ''))
    if (!parPoint.has(x.identifiant)) parPoint.set(x.identifiant, new Map())
    parPoint.get(x.identifiant).set(d, l.join(' '))
  }
}
let sans = 0
for (const p of points) {
  const m = parPoint.get(p.i)
  if (!m?.size) { sans++; continue }
  const n = Array.from({ length: 7 }, () => new Map())
  for (const [d, h] of m) { const s = n[(new Date(d + 'T12:00Z').getUTCDay() + 6) % 7]; s.set(h, (s.get(h) ?? 0) + 1) }
  p.h = n.map((s) => [...s].sort((a, b) => b[1] - a[1] || b[0].length - a[0].length)[0]?.[0] ?? '')
  const e = [...m].filter(([d, h]) => d <= limite && h !== p.h[(new Date(d + 'T12:00Z').getUTCDay() + 6) % 7]).sort()
  if (e.length) p.e = Object.fromEntries(e)
}
console.log('@ Sans horaires', sans, '; toujours fermés', points.filter((p) => p.h?.every((x) => !x)).length)
const avant = existsSync('v1/poste.json') ? lireJson('v1/poste.json').points.length : 0
const erreur = points.length < 200 ? 'trop peu de points' : points.length < avant * 0.8 ? `${points.length} points contre ${avant}` : sans > points.length * 0.3 ? 'trop de points sans horaires' : ''
if (erreur) { console.log('@ ECHEC', erreur); process.exit(1) }
ecrireJson('v1/poste.json', { date: jour, points: points.sort((a, b) => a.i.localeCompare(b.i)) })
for (const c of ['78557', '78517', '28140']) console.log('@', nomsCommunes.get(c), JSON.stringify(points.filter((x) => x.c === c)))
