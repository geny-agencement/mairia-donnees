// Découvre les sites qui annoncent des sorties en plus des mairies, et écrit sources/agendas.json.
// Salles, musées, médiathèques et offices de tourisme : OpenStreetMap (ODbL). Intercommunalités : annuaire de service-public.fr.
// `t` : site d'un territoire, dont chaque annonce doit nommer sa commune. Ajouts à la main : sources/agendas-plus.json.
import { existsSync } from 'node:fs'
import { DEPARTEMENTS, cadres, chercheur, communesDe, ecrireJson, lireJson } from './outils.mjs'

const communes = communesDe(), proche = chercheur(communes), ZONES = cadres(communes, 0.02).map(([o, s, e, n]) => `(${s.toFixed(3)},${o.toFixed(3)},${n.toFixed(3)},${e.toFixed(3)})`)
const UA = { 'user-agent': 'mairia-donnees (+https://github.com/geny-agencement/mairia-donnees)' }, attendre = (ms) => new Promise((r) => setTimeout(r, ms))
const hote = (u) => { try { return new URL(u).hostname.toLowerCase().replace(/^www\./, '') } catch { return '' } }
const mairies = new Set(communes.map((c) => hote(c.site)).filter(Boolean)), codes = new Map(communes.map((c) => [c.code, c]))
// Réseaux sociaux, billetteries, agendas commerciaux et chaînes : jamais lus.
const EXCLUS = /facebook|instagram|twitter|youtube|tripadvisor|google|wikipedia|wixsite\.com$|billetweb|helloasso|fnac|ticketmaster|booking|airbnb|petitfute|pagesperso|pathe|ugc|cgr|kinepolis|allocine|laserquest|bowling|escape|gouv\.fr$|education|ac-versailles|paroisse|catholique|service-public|openagenda|a[eé]ro|poney|equestre|xpradio|explosyves|cgt\.fr|mariages\.net|chateauform|normandie-tourisme|bib\.uvsq|billard/
const sites = new Map(), ajouter = (x, plus) => {
  const h = hote(x.u)
  if (!h || (!plus && (EXCLUS.test(h) || mairies.has(h)))) return
  const v = sites.get(h)
  if (v) { v.nb++; if (x.t) v.t = 1 } else sites.set(h, { ...x, nb: 1 })
}
for (const x of lireJson('sources/agendas-plus.json')) ajouter({ ...x, fixe: 1, p: [codes.get(x.c).lon, codes.get(x.c).lat] }, true)

const requete = (zone) => `[out:json][timeout:170];(${['nwr["amenity"~"^(theatre|arts_centre|library|events_venue|community_centre|music_venue|concert_hall|conference_centre|exhibition_centre)$"]', 'nwr["tourism"~"^(museum|gallery)$"]', 'nwr["tourism"="information"]["information"~"^(office|visitor_centre)$"]', 'nwr["historic"~"^(castle|manor|abbey)$"]'].flatMap((f) => ['website', 'contact:website'].map((k) => `${f}["${k}"]${zone};`)).join('')});out tags center;`
let recu = new Map()
for (const zone of ZONES) {
  let lu
  for (let i = 0; i < 6 && !lu; i++) {
    try { const r = await fetch(['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'][i % 2], { method: 'POST', body: 'data=' + encodeURIComponent(requete(zone)), signal: AbortSignal.timeout(200000), headers: { ...UA, 'content-type': 'application/x-www-form-urlencoded' } }); if (r.ok) lu = (await r.json()).elements; else console.log('overpass', r.status) } catch (x) { console.log('overpass', x.message) }
    if (!lu) await attendre(30000)
  }
  if (!lu) { recu = null; break }
  for (const x of lu) recu.set(x.type + x.id, x)
}
recu &&= [...recu.values()]
if (!recu) { console.log('@ ECHEC OpenStreetMap ne répond pas : liste précédente gardée'); process.exit(1) }
for (const { lat, lon, center, tags: t } of recu) {
  const p = { lat: lat ?? center?.lat, lon: lon ?? center?.lon }, [km, c] = proche(p)
  if (!c || km > 4 || Object.keys(t).some((k) => /^(disused|abandoned)/.test(k))) continue
  let u = (t.website ?? t['contact:website']).split(';')[0].trim(); if (!/^https?:/.test(u)) u = 'https://' + u
  ajouter({ n: t.name ?? '', c: c.code, u, p: [+p.lon.toFixed(4), +p.lat.toFixed(4)], ...(t.tourism === 'information' && { t: 1 }) })
}
for (const d of DEPARTEMENTS) {
  const l = []
  for (const mot of ['communauté de communes', "communauté d'agglomération", 'communauté urbaine', 'office de tourisme']) {
    const r = await fetch(`https://api-lannuaire.service-public.gouv.fr/api/explore/v2.1/catalog/datasets/api-lannuaire-administration/records?${new URLSearchParams({ where: `search(nom, "${mot}") AND startswith(code_insee_commune, "${d}")`, select: 'nom,site_internet,code_insee_commune', limit: '100' })}`, { headers: UA })
    if (r.ok) l.push(...(await r.json()).results); else console.log('annuaire', r.status, (await r.text()).slice(0, 200))
  }
  console.log('@ Intercommunalités', d, l.length, l.map((x) => x.nom).join(' ; ').slice(0, 700))
  for (const x of l) { const u = JSON.parse(x.site_internet || '[]')[0]?.valeur, c = codes.get(x.code_insee_commune); if (u && c) ajouter({ n: x.nom, c: c.code, u, p: [c.lon, c.lat], t: 1 }) }
}
// La vraie commune de chaque lieu : hors de nos départements, on garde son nom sans l'attribuer à une voisine.
for (const x of sites.values()) if (!x.t && !x.fixe) {
  try { const [g] = await (await fetch(`https://geo.api.gouv.fr/communes?lat=${x.p[1]}&lon=${x.p[0]}&fields=code,nom`, { headers: UA })).json(); if (g && !codes.has(g.code)) { x.c = ''; x.v = g.nom } else if (g) x.c = g.code } catch { /* commune la plus proche */ }
  await attendre(60)
}
const l = [...sites.values()].map(({ nb, ...x }) => (nb > 2 && !x.t ? { ...x, t: 1 } : x)).sort((a, b) => hote(a.u).localeCompare(hote(b.u)))
const avant = existsSync('sources/agendas.json') ? lireJson('sources/agendas.json').length : 0
console.log('@ Sites', l.length, 'dont territoires', l.filter((x) => x.t).length)
if (l.length < avant * 0.7) { console.log('@ ECHEC liste trop courte', l.length, 'contre', avant); process.exit(1) }
ecrireJson('sources/agendas.json', l)
