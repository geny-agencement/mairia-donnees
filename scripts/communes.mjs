// Fabrique sources/communes.json : communes des départements de zone.json, mairies et hameaux.
// Sources (Licence Ouverte) : geo.api.gouv.fr, annuaire de service-public, BD TOPO de l'IGN.
import { mkdirSync } from 'node:fs'
import { DEPARTEMENTS, ecrireJson, ensemble } from './outils.mjs'

const pause = (ms) => new Promise((r) => setTimeout(r, ms))
async function lire(url, essais = 4) {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(60000), headers: { 'user-agent': 'mairia-donnees' } })
      if (!r.ok) throw new Error(`${r.status} ${(await r.text()).slice(0, 200)}`)
      return await r.json()
    } catch (e) {
      if (i >= essais) throw new Error(`${url} : ${e.message}`)
      await pause(i * 1500)
    }
  }
}
const dansAnneau = ([x, y], a) => {
  let d = false
  for (let i = 0, j = a.length - 1; i < a.length; j = i++) {
    const [xi, yi] = a[i], [xj, yj] = a[j]
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) d = !d
  }
  return d
}
const dansContour = (p, g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some((poly) => dansAnneau(p, poly[0]) && !poly.slice(1).some((t) => dansAnneau(p, t)))
const json = (s) => { try { return typeof s === 'string' ? JSON.parse(s) : s ?? [] } catch { return [] } }
const arrondi = (n) => Math.round(n * 1e5) / 1e5

/* 1. Communes */
const toutes = (await Promise.all(DEPARTEMENTS.map((d) => lire(`https://geo.api.gouv.fr/departements/${d}/communes?fields=nom,code,codesPostaux,centre,mairie,population,contour`)))).flat()
const point = (c) => (c.mairie ?? c.centre).coordinates
const anneaux = (g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates)
const boite = (g) => { const P = anneaux(g).flatMap((p) => p[0]), X = P.map((p) => p[0]), Y = P.map((p) => p[1]); return [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)] }
const communes = toutes.map((c) => ({ ...c, b: boite(c.contour) })).sort((a, b) => a.nom.localeCompare(b.nom, 'fr'))
console.log(`@ ${communes.length} communes`)

/* 2. Mairies */
const ANNUAIRE = 'https://api-lannuaire.service-public.gouv.fr/api/explore/v2.1/catalog/datasets/api-lannuaire-administration/records'
const jours = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
const h = (s) => { const [a, b] = s.split(':'); return `${Number(a)}h${b === '00' ? '' : b}` }
function horaires(plages) {
  const res = []
  for (const p of plages) {
    const i = jours.indexOf(p.nom_jour_debut), j = jours.indexOf(p.nom_jour_fin || p.nom_jour_debut)
    if (i < 0) continue
    const l = [[p.valeur_heure_debut_1, p.valeur_heure_fin_1], [p.valeur_heure_debut_2, p.valeur_heure_fin_2]].filter(([a, b]) => a && b).map(([a, b]) => `${h(a)} à ${h(b)}`)
    const note = (p.commentaire ?? '').trim().replace(/^\((.*)\)$/s, '$1').replace(/\.$/, '')
    const com = note ? ` (${note})` : ''
    if (l.length) for (let k = i; k <= j; k++) res.push({ jour: jours[k], heures: l.join(', ') + com, k })
  }
  return res.sort((a, b) => a.k - b.k).map(({ k, ...x }) => x)
}
async function mairie(c) {
  const q = new URLSearchParams({ where: `code_insee_commune="${c.code}" and pivot like "mairie"`, limit: '20' })
  const { results } = await lire(`${ANNUAIRE}?${q}`)
  const l = results.filter((r) => json(r.pivot).some((p) => p.type_service_local === 'mairie'))
  // Une commune nouvelle peut avoir des mairies déléguées : la principale d'abord.
  l.sort((a, b) => /délégu|annexe/i.test(a.nom) - /délégu|annexe/i.test(b.nom))
  if (l.length < 1) console.log(`  ${c.nom} : ${l.length} mairies`, l.map((x) => x.nom).join(' | '))
  return l[0]
}
async function siteVivant(url) {
  try {
    const r = await fetch(url, { redirect: 'follow', signal: AbortSignal.timeout(20000), headers: { 'user-agent': 'Mozilla/5.0 (compatible; mairia-donnees)' } })
    // Nom de domaine perdu par la mairie et repris par un site de jeux ou de vente : on n'y envoie personne.
    const titre = (await r.text()).match(/<title[^>]*>([\s\S]*?)<\/title>/i)?.[1] ?? ''
    if (/casino|slot|togel|poker|\bbet\b|betting|\d{3}manis|judi|gacor|viagra|porn|domain (is )?for sale|domaine (est )?à vendre/i.test(titre + ' ' + r.url)) { console.log('@ SITE DÉTOURNÉ', url, '->', r.url); return { statut: 0, url: '', detourne: true } }
    return { statut: r.status, url: r.url }
  } catch (e) { return { statut: 0, url, erreur: e.cause?.code ?? e.message } }
}

/* 3. Hameaux et quartiers (IGN) */
const lieux = [], vusIgn = new Set()
for (const d of DEPARTEMENTS) {
  const l = communes.filter((c) => c.code.startsWith(d)), [x0, y0, x1, y1] = [0, 1, 2, 3].map((i) => l.reduce((m, c) => Math[i < 2 ? 'min' : 'max'](m, c.b[i]), i < 2 ? Infinity : -Infinity))
  for (let debut = 0; ; debut += 1000) {
    const q = new URLSearchParams({ service: 'WFS', version: '2.0.0', request: 'GetFeature', typeNames: 'BDTOPO_V3:zone_d_habitation', outputFormat: 'application/json', srsName: 'EPSG:4326', count: '1000', startIndex: String(debut), sortBy: 'cleabs', CQL_FILTER: `BBOX(geometrie,${x0},${y0},${x1},${y1},'CRS:84')` })
    const { features } = await lire(`https://data.geopf.fr/wfs/ows?${q}`)
    for (const f of features) if (!vusIgn.has(f.id)) { vusIgn.add(f.id); lieux.push(f) }
    if (features.length < 1000) break
  }
}
const compte = {}
for (const f of lieux) { const k = `${f.properties.nature} / ${f.properties.nature_detaillee} / ${f.properties.importance}`; compte[k] = (compte[k] ?? 0) + 1 }
console.log('Lieux IGN', lieux.length, compte)
console.log('Exemple', JSON.stringify(lieux[0]?.properties), JSON.stringify(lieux[0]?.geometry).slice(0, 200))
const plat = (g) => g.flat(Infinity)
const centreDe = (g) => { const a = plat(g.coordinates), pas = /Z/.test(g.type) || (g.type !== 'Point' && firstLen(g.coordinates) === 3) || (g.type === 'Point' && a.length === 3) ? 3 : 2; let x = 0, y = 0, n = 0; for (let i = 0; i < a.length; i += pas) { x += a[i]; y += a[i + 1]; n++ } return [x / n, y / n] }
const firstLen = (c) => (typeof c[0] === 'number' ? c.length : firstLen(c[0]))

const habites = lieux.filter((f) => f.properties.toponyme && ['Lieu-dit habité', 'Quartier'].includes(f.properties.nature) && !['Résidence', 'Hôtel particulier'].includes(f.properties.nature_detaillee)).map((f) => ({ nom: f.properties.toponyme[0].toUpperCase() + f.properties.toponyme.slice(1), p: centreDe(f.geometry) }))

/* 4. Assemblage */
const res = []
await ensemble(communes, 10, async (c) => {
  const m = await mairie(c).catch((e) => { console.log('ECHEC mairie', c.nom, e.message.slice(0, 120)) })
  const a = json(m?.adresse).find((x) => x.type_adresse === 'Adresse') ?? json(m?.adresse)[0]
  const brut = json(m?.site_internet)[0]?.valeur ?? ''
  const v = brut ? await siteVivant(brut) : null
  if (brut && v.statut !== 200) console.log(`  site ${c.nom} ${brut} -> ${v.statut} ${v.url !== brut ? v.url : ''} ${v.erreur ?? ''}`)
  const vus = new Set([c.nom.toLowerCase()])
  const hameaux = habites
    .filter(({ p }) => p[0] >= c.b[0] && p[0] <= c.b[2] && p[1] >= c.b[1] && p[1] <= c.b[3])
    .filter((f) => dansContour(f.p, c.contour))
    .sort((x, y) => x.nom.localeCompare(y.nom, 'fr'))
    .filter((f) => !vus.has(f.nom.toLowerCase()) && vus.add(f.nom.toLowerCase()))
    .map((f) => ({ nom: f.nom, lon: arrondi(f.p[0]), lat: arrondi(f.p[1]) }))
  const [lon, lat] = point(c)
  res.push({
    code: c.code, nom: c.nom, codesPostaux: c.codesPostaux, population: c.population, lon: arrondi(lon), lat: arrondi(lat),
    adresse: a ? [[a.complement1, a.complement2, a.numero_voie, a.service_distribution].filter(Boolean).join(', '), `${a.code_postal} ${a.nom_commune}`].filter(Boolean).join(', ') : '',
    tel: json(m?.telephone)[0]?.valeur ?? '', email: (m?.adresse_courriel ?? '').split(';')[0].trim(), site: v?.detourne ? '' : v?.statut === 200 ? v.url : brut,
    horaires: horaires(json(m?.plage_ouverture)), hameaux,
  })
  await pause(200)
})
res.sort((a, b) => a.nom.localeCompare(b.nom, 'fr'))
if (res.filter((c) => c.adresse).length < res.length * 0.9) throw new Error('Trop de mairies manquantes : fichier précédent gardé')
mkdirSync('sources', { recursive: true })
ecrireJson('sources/communes.json', { source: "geo.api.gouv.fr, annuaire de service-public, BD TOPO (IGN)", date: new Date().toISOString().slice(0, 10), communes: res })
console.log(`@ Sans mail : ${res.filter((c) => !c.email).length}, sans site : ${res.filter((c) => !c.site).length}, sans horaires : ${res.filter((c) => !c.horaires.length).length}, sans adresse : ${res.filter((c) => !c.adresse).map((c) => c.nom)}`)
console.log(`Sans mail : ${res.filter((c) => !c.email).map((c) => c.nom)}\nSans site : ${res.filter((c) => !c.site).map((c) => c.nom)}\nSans horaires : ${res.filter((c) => !c.horaires.length).map((c) => c.nom)}\nHameaux : ${res.reduce((n, c) => n + c.hameaux.length, 0)}`)
